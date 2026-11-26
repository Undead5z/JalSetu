from fastapi import APIRouter, Depends, HTTPException, Query
from pathlib import Path
import json
import hashlib
from app.data_pipeline.jrc_comparison import compare, VERSION as JRC_COMPARISON_VERSION
from app.services.jrc_cache import SCHEMA as JRC_CACHE_SCHEMA, fingerprint, valid as valid_jrc_cache
from app.services.jrc_concurrency import capacity, configure, keyed
from pydantic import BaseModel, Field
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.session import get_db
from app.repositories import catalog
from app.schemas.common import ApiResponse, HealthStatus
from app.models.entities import AuditLog, DataImportJob, DatasetSource, GroundwaterObservation, RainfallObservation, Region, SavedReport, SurfaceWaterObservation, UserProfile
from app.services.gemini_assessment import AssessmentRequest, GeminiAssessmentService
from app.services.reporting import EvidenceReportRequest, generate_evidence_report
from app.services.report_context import build_report_context
from app.services.auth import AuthenticatedUser, auth_is_configured, require_admin, require_user
from app.services.surface_water import compare_area_hectares

router = APIRouter()
settings = get_settings()
configure(settings.jrc_comparison_concurrency)


class SaveReportRequest(BaseModel):
    title: str = Field(min_length=3, max_length=250)
    report_path: str | None = None
    parameters: dict = Field(default_factory=dict)


def owned_profile(db: Session, user: AuthenticatedUser) -> UserProfile:
    profile = db.query(UserProfile).filter(UserProfile.auth_subject == user.subject).one_or_none()
    if profile is None:
        raise HTTPException(401, detail={"code": "profile_not_found", "message": "The authenticated user profile is unavailable."})
    return profile


def response(data: list[dict], empty_message: str) -> ApiResponse[list[dict]]:
    return ApiResponse(data=data, meta={} if data else {"message": empty_message})


@router.get("/health", response_model=ApiResponse[HealthStatus], tags=["system"])
def health_check() -> ApiResponse[HealthStatus]:
    return ApiResponse(data=HealthStatus(status="ok", service=settings.app_name, environment=settings.environment))


@router.get("/auth/status", response_model=ApiResponse[dict], tags=["auth"])
def auth_status() -> ApiResponse[dict]:
    return ApiResponse(data={"configured": auth_is_configured(), "setup": "Set VITE_SUPABASE_URL/VITE_SUPABASE_ANON_KEY in the frontend and JALSETU_SUPABASE_URL/JALSETU_SUPABASE_ANON_KEY on the API."})


@router.get("/auth/me", response_model=ApiResponse[dict], tags=["auth"])
def current_user(user: AuthenticatedUser = Depends(require_user)) -> ApiResponse[dict]:
    return ApiResponse(data={"email": user.email, "role": user.role})


@router.get("/admin/overview", response_model=ApiResponse[dict], tags=["admin"])
def admin_overview(db: Session = Depends(get_db), _: AuthenticatedUser = Depends(require_admin)) -> ApiResponse[dict]:
    validated = db.query(SurfaceWaterObservation).count() + db.query(GroundwaterObservation).count() + db.query(RainfallObservation).count()
    return ApiResponse(data={"registered_datasets": db.query(DatasetSource).count(), "completed_imports": db.query(DataImportJob).filter(DataImportJob.status == "completed").count(), "failed_imports": db.query(DataImportJob).filter(DataImportJob.status == "failed").count(), "validated_observations": validated, "supported_regions": db.query(Region).count()})


@router.get("/admin/import-jobs", response_model=ApiResponse[list[dict]], tags=["admin"])
def admin_import_jobs(db: Session = Depends(get_db), _: AuthenticatedUser = Depends(require_admin)) -> ApiResponse[list[dict]]:
    jobs = db.query(DataImportJob).order_by(DataImportJob.created_at.desc()).limit(100).all()
    return ApiResponse(data=[{"id": job.id, "source_id": job.source_id, "status": job.status, "records_read": job.records_read, "records_imported": job.records_imported, "error_message": job.error_message, "completed_at": job.completed_at.isoformat() if job.completed_at else None} for job in jobs])


@router.get("/admin/audit-log", response_model=ApiResponse[list[dict]], tags=["admin"])
def admin_audit_log(db: Session = Depends(get_db), _: AuthenticatedUser = Depends(require_admin)) -> ApiResponse[list[dict]]:
    entries = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return ApiResponse(data=[{"id": item.id, "action": item.action, "entity_type": item.entity_type, "entity_id": item.entity_id, "created_at": item.created_at.isoformat()} for item in entries])


@router.get("/regions", response_model=ApiResponse[list[dict]], tags=["regions"])
def list_regions(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.regions(db), "No verified regional datasets have been imported.")


@router.get("/water-bodies", response_model=ApiResponse[list[dict]], tags=["water bodies"])
def list_water_bodies(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.water_bodies(db), "No verified water-body datasets have been imported.")


@router.get("/monitoring-stations", response_model=ApiResponse[list[dict]], tags=["monitoring stations"])
def list_monitoring_stations(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.stations(db), "No verified monitoring-station datasets have been imported.")


@router.get("/groundwater-wells", response_model=ApiResponse[list[dict]], tags=["groundwater wells"])
def list_groundwater_wells(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.groundwater_well_catalogue(db), "No KWRIS groundwater well directories have been imported.")


@router.get("/hydrometeorological-stations", response_model=ApiResponse[list[dict]], tags=["hydrometeorological stations"])
def list_hydrometeorological_stations(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.hydrometeorological_stations(db), "No verified hydrometeorological station directories have been imported.")


@router.get("/datasets", response_model=ApiResponse[list[dict]], tags=["datasets"])
def list_datasets(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return response(catalog.datasets(db), "No dataset manifests have been registered in the database.")


def observation_response(kind: str, db: Session) -> ApiResponse[list[dict]]:
    return response(catalog.observations(db, kind), "No verified observations have been imported.")


@router.get("/surface-water/observations", response_model=ApiResponse[list[dict]], tags=["surface water"])
def surface_water_observations(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return observation_response("surface-water", db)


@router.get("/surface-water/common-footprint-comparison", tags=["surface water"])
def common_footprint_comparison(region_id: int, baseline_year: int, comparison_year: int, month: int = Query(..., ge=1, le=12), db: Session = Depends(get_db)) -> dict:
    if baseline_year == comparison_year: raise HTTPException(422, detail={"code":"identical_periods","message":"Baseline and comparison periods must differ."})
    region = db.get(Region, region_id)
    if region is None or region.region_type != "district" or not region.geometry_geojson: raise HTTPException(404, detail={"code":"district_not_found","message":"A verified district geometry is required."})
    root = Path(__file__).resolve().parents[3]; rasters = root / "data" / "raw" / "surface_water" / "jrc_gsw_v15" / "monthly_history"
    def source(year: int) -> Path:
        matches = list(rasters.glob(f"monthlyhistory_70E_20N_v1_5_{year}_{month:02d}.tif"))
        if len(matches) != 1: raise HTTPException(404, detail={"code":"source_period_unavailable","message":"Requested JRC monthly source is unavailable."})
        return matches[0]
    baseline, newer = source(baseline_year), source(comparison_year)
    cache=root/"data"/"generated"/"jrc_comparisons"; cache.mkdir(parents=True,exist_ok=True); identity={"region":region_id,"geometry_sha256":hashlib.sha256(json.dumps(region.geometry_geojson,sort_keys=True).encode()).hexdigest(),"baseline_period":f"{baseline_year}-{month:02d}-01","comparison_period":f"{comparison_year}-{month:02d}-01","baseline_sha256":fingerprint(baseline,cache),"comparison_sha256":fingerprint(newer,cache),"version":JRC_COMPARISON_VERSION,"schema":JRC_CACHE_SCHEMA}; key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest(); target=cache/f"{key}.json"
    def cached() -> dict | None:
        try:
            payload=json.loads(target.read_text())
            return payload['result'] if valid_jrc_cache(payload,identity) else None
        except (FileNotFoundError,json.JSONDecodeError,KeyError): return None
    result=cached(); hit=result is not None
    if result is None:
        try:
            with keyed(key):
                result=cached(); hit=result is not None
                if result is None:
                    with capacity(): result=compare(region.geometry_geojson,baseline,newer,f"{baseline_year}-{month:02d}-01",f"{comparison_year}-{month:02d}-01",region_id)
                    tmp=target.with_suffix('.tmp'); tmp.write_text(json.dumps({"cache_schema":JRC_CACHE_SCHEMA,"identity":identity,"result":result})); tmp.replace(target); hit=False
        except ValueError as exc: raise HTTPException(422, detail={"code":"raster_incompatible","message":str(exc)})
        except Exception: raise HTTPException(500, detail={"code":"comparison_failed","message":"Comparison processing failed."})
    return {"data":{**result,"district_name":region.district,"attribution":"JRC Global Surface Water / EC JRC/Google"},"meta":{"cache_hit":hit}}

@router.get("/surface-water/overlays", response_model=ApiResponse[list[dict]], tags=["surface water"])
def surface_water_overlays(region_id: int | None = None, product: str | None = None, year: int | None = None, month: int | None = Query(None, ge=1, le=12)) -> ApiResponse[list[dict]]:
    manifest = Path(__file__).resolve().parents[3] / "data" / "generated" / "jrc_overlays" / "manifest.json"
    if not manifest.exists(): return response([], "No generated surface-water overlays are available.")
    assets = json.loads(manifest.read_text()).get("assets", [])
    selected = [item for item in assets if (region_id is None or item["region_id"] == region_id) and (product is None or item["product"] == product) and (year is None or item.get("observation_date", "").startswith(str(year))) and (month is None or item.get("observation_date", "")[5:7] == f"{month:02d}")]
    return response(selected, "No generated surface-water overlays match this selection.")


@router.get("/surface-water/comparison", response_model=ApiResponse[dict], tags=["surface water"])
def surface_water_comparison(reference_id: int, newer_id: int, db: Session = Depends(get_db)) -> ApiResponse[dict]:
    reference = db.get(SurfaceWaterObservation, reference_id)
    newer = db.get(SurfaceWaterObservation, newer_id)
    if reference is None or newer is None:
        raise HTTPException(status_code=404, detail={"code": "resource_not_found", "message": "One or both surface-water observations were not found."})
    if reference.unit != "ha" or newer.unit != "ha":
        raise HTTPException(status_code=422, detail={"code": "incompatible_unit", "message": "Surface-water area comparison requires hectare observations."})
    result = compare_area_hectares(reference.value, newer.value)
    return ApiResponse(data={"reference_id": reference.id, "newer_id": newer.id, "reference_date": reference.observation_date.isoformat(), "newer_date": newer.observation_date.isoformat(), "reference_area_ha": result.reference_area_ha, "newer_area_ha": result.newer_area_ha, "absolute_change_ha": result.absolute_change_ha, "percentage_change": result.percentage_change, "warning": result.warning})


@router.get("/groundwater/observations", response_model=ApiResponse[list[dict]], tags=["groundwater"])
def groundwater_observations(db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    return observation_response("groundwater", db)


@router.get("/rainfall/observations", response_model=ApiResponse[list[dict]], tags=["rainfall"])
def rainfall_observations(region_id: int | None = None, measurement_type: str | None = None, frequency: str | None = None, start_date: str | None = None, end_date: str | None = None, db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    items = catalog.observations(db, "rainfall")
    if frequency: measurement_type = {"monthly": "monthly_precipitation", "annual": "annual_precipitation"}.get(frequency, "__invalid__")
    items = [item for item in items if (region_id is None or item.get("region_id") == region_id) and (measurement_type is None or item["measurement_type"] == measurement_type) and (start_date is None or item["observation_date"] >= start_date) and (end_date is None or item["observation_date"] <= end_date)]
    return response(items, "No verified rainfall observations match this selection.")


@router.get("/observations/{observation_type}", response_model=ApiResponse[list[dict]], tags=["observations"], deprecated=True)
def list_observations(observation_type: str, db: Session = Depends(get_db)) -> ApiResponse[list[dict]]:
    if observation_type not in {"surface-water", "groundwater", "rainfall"}:
        raise HTTPException(status_code=404, detail={"code": "resource_not_found", "message": "Unknown observation type."})
    return observation_response(observation_type, db)


@router.get("/comparisons", response_model=ApiResponse[list[dict]], tags=["comparisons"])
def list_comparisons() -> ApiResponse[list[dict]]:
    return ApiResponse(data=[], meta={"message": "Comparisons require compatible, imported source data."})


@router.post("/intelligence/ai-assessment", response_model=ApiResponse[dict], tags=["intelligence"])
def ai_assessment(request: AssessmentRequest, db: Session = Depends(get_db)) -> ApiResponse[dict]:
    models = {"surface_water": SurfaceWaterObservation, "groundwater": GroundwaterObservation, "rainfall": RainfallObservation}
    for evidence in request.evidence:
        try:
            kind, raw_id = evidence.evidence_id.split(":", 1)
            observation = db.get(models[kind], int(raw_id))
        except (KeyError, ValueError):
            observation = None
        if observation is None:
            raise HTTPException(status_code=422, detail={"code": "unsupported_evidence", "message": f"Evidence reference {evidence.evidence_id} does not exist."})
        if evidence.value != observation.value or evidence.unit != observation.unit or evidence.observation_date != observation.observation_date.isoformat():
            raise HTTPException(status_code=422, detail={"code": "evidence_mismatch", "message": f"Evidence reference {evidence.evidence_id} does not match stored data."})
    result = GeminiAssessmentService().explain(request)
    return ApiResponse(data=result.model_dump())


@router.post("/reports/evidence", tags=["reports"])
def evidence_report(request: EvidenceReportRequest, db: Session = Depends(get_db)) -> Response:
    models = {"surface_water": SurfaceWaterObservation, "groundwater": GroundwaterObservation, "rainfall": RainfallObservation}
    for evidence in request.evidence:
        try:
            kind, raw_id = evidence.evidence_id.split(":", 1)
            observation = db.get(models[kind], int(raw_id))
        except (KeyError, ValueError):
            observation = None
        if observation is None or evidence.value != observation.value or evidence.unit != observation.unit or evidence.observation_date != observation.observation_date.isoformat():
            raise HTTPException(status_code=422, detail={"code": "invalid_report_evidence", "message": f"Evidence reference {evidence.evidence_id} is missing or does not match stored data."})
    pdf, report_id = generate_evidence_report(request, build_report_context(request, db))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{report_id}.pdf"', "X-Report-ID": report_id})


@router.get("/reports/saved", response_model=ApiResponse[list[dict]], tags=["reports"])
def list_saved_reports(db: Session = Depends(get_db), user: AuthenticatedUser = Depends(require_user)) -> ApiResponse[list[dict]]:
    profile = owned_profile(db, user)
    reports = db.query(SavedReport).filter(SavedReport.user_id == profile.id).order_by(SavedReport.created_at.desc()).all()
    return ApiResponse(data=[{"id": item.id, "title": item.title, "report_path": item.report_path, "parameters": item.parameters or {}, "created_at": item.created_at.isoformat(), "status": "saved"} for item in reports])


@router.post("/reports/saved", response_model=ApiResponse[dict], tags=["reports"])
def save_report(payload: SaveReportRequest, db: Session = Depends(get_db), user: AuthenticatedUser = Depends(require_user)) -> ApiResponse[dict]:
    profile = owned_profile(db, user)
    report = SavedReport(user_id=profile.id, title=payload.title, report_path=payload.report_path, parameters=payload.parameters)
    db.add(report); db.commit(); db.refresh(report)
    return ApiResponse(data={"id": report.id, "title": report.title, "status": "saved"})


@router.delete("/reports/saved/{report_id}", status_code=204, tags=["reports"])
def delete_saved_report(report_id: int, db: Session = Depends(get_db), user: AuthenticatedUser = Depends(require_user)) -> Response:
    profile = owned_profile(db, user)
    report = db.query(SavedReport).filter(SavedReport.id == report_id, SavedReport.user_id == profile.id).one_or_none()
    if report is None:
        raise HTTPException(404, detail={"code": "report_not_found", "message": "Report not found in your workspace."})
    db.delete(report); db.commit()
    return Response(status_code=204)


@router.post("/reports", tags=["reports"])
def generate_report() -> None:
    raise HTTPException(status_code=501, detail={"code": "not_implemented", "message": "Report generation is not available yet."})
