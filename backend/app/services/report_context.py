"""Server-side context for evidence reports; never trusts client analytical values."""
from collections import defaultdict
from pathlib import Path
import json
from sqlalchemy.orm import Session
from app.models.entities import DatasetSource, GroundwaterObservation, GroundwaterWellCatalogue, MonitoringStation, RainfallObservation, Region, SurfaceWaterObservation
from app.services.reporting import EvidenceReportRequest


def _coverage(row):
    metadata = row.quality_metadata or {}
    value = metadata.get("valid_cell_coverage_percent", metadata.get("coverage_percent"))
    return float(value) if isinstance(value, (int, float)) else None


def _unique(rows):
    grouped = defaultdict(list)
    for row in rows: grouped[row.observation_date.isoformat()].append(row)
    return {date: items[0] for date, items in grouped.items() if len(items) == 1}


def build_report_context(request: EvidenceReportRequest, db: Session) -> dict:
    selected = {}
    for evidence in request.evidence:
        kind, raw_id = evidence.evidence_id.split(":", 1)
        model = {"rainfall": RainfallObservation, "surface_water": SurfaceWaterObservation}.get(kind)
        if model:
            selected[kind] = db.get(model, int(raw_id))
    rainfall, water = selected.get("rainfall"), selected.get("surface_water")
    region_id = rainfall.region_id if rainfall else water.region_id if water else None
    region = db.get(Region, region_id) if region_id else None
    rain_rows = db.query(RainfallObservation).filter(RainfallObservation.region_id == region_id, RainfallObservation.measurement_type == "monthly_precipitation", RainfallObservation.unit == "mm/month").all() if region_id else []
    water_rows = db.query(SurfaceWaterObservation).filter(SurfaceWaterObservation.region_id == region_id, SurfaceWaterObservation.measurement_type == "district_detected_water_area", SurfaceWaterObservation.unit == "km2").all() if region_id else []
    r, w = _unique(rain_rows), _unique(water_rows)
    pairs = [{"date": date, "rain": row, "water": w[date]} for date, row in r.items() if date in w]
    date = water.observation_date.isoformat() if water else rainfall.observation_date.isoformat() if rainfall else ""
    same = [pair for pair in pairs if pair["date"][5:7] == date[5:7] and pair["date"] != date]
    def mean(values): return sum(values) / len(values) if values else None
    rm, wm = mean([x["rain"].value for x in same]), mean([x["water"].value for x in same])
    screened = [x for x in pairs if _coverage(x["rain"]) is not None and _coverage(x["water"]) is not None and _coverage(x["rain"]) >= 95 and _coverage(x["water"]) >= 95]
    correlation = None
    if len(screened) >= 12:
        xs, ys = [x["rain"].value for x in screened], [x["water"].value for x in screened]; ax, ay = mean(xs), mean(ys)
        denominator = (sum((x-ax)**2 for x in xs) * sum((y-ay)**2 for y in ys)) ** .5
        if denominator: correlation = sum((x-ax)*(y-ay) for x, y in zip(xs, ys)) / denominator
    sources = {source.id: source for source in db.query(DatasetSource).all()}
    root = Path(__file__).resolve().parents[3]
    manifest = root / "data" / "generated" / "jrc_overlays" / "manifest.json"
    overlay = None
    if manifest.exists() and water:
        try:
            assets = json.loads(manifest.read_text()).get("assets", [])
            overlay = next((item for item in assets if item.get("region_id") == region_id and item.get("product") == "monthly" and item.get("observation_date") == date), None)
        except (OSError, json.JSONDecodeError):
            overlay = None
    try:
        pilot_boundaries = json.loads((root / "data" / "raw" / "boundaries" / "jalsetu_four_district_boundaries.geojson").read_text()).get("features", [])
    except (OSError, json.JSONDecodeError):
        pilot_boundaries = []
    if overlay:
        asset = root / "data" / "generated" / "jrc_overlays" / overlay.get("path", "")
        overlay = {**overlay, "file_path": str(asset)} if asset.is_file() else None
    stations = db.query(MonitoringStation).filter(MonitoringStation.region_id == region_id).count() if region_id else 0
    wells = db.query(GroundwaterWellCatalogue).filter(GroundwaterWellCatalogue.region_id == region_id).count() if region_id else 0
    measurements = db.query(GroundwaterObservation).join(MonitoringStation).filter(MonitoringStation.region_id == region_id).count() if region_id else 0
    return {"region": region, "rainfall": rainfall, "surface_water": water, "rainfall_history": rain_rows, "surface_history": water_rows, "rain_reference": rm, "water_reference": wm, "reference_count": len(same), "pairs": pairs, "screened": screened, "correlation": correlation, "sources": sources, "overlay": overlay, "pilot_boundaries": pilot_boundaries, "groundwater": {"stations": stations, "wells": wells, "measurements": measurements}}
