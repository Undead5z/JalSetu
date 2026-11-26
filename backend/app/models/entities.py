from datetime import date, datetime
from typing import Any
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Timestamped(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DatasetSource(Timestamped):
    __tablename__ = "dataset_sources"
    name: Mapped[str] = mapped_column(String(200), unique=True)
    source_identifier: Mapped[str] = mapped_column(String(200), unique=True)
    provider: Mapped[str] = mapped_column(String(200))
    license: Mapped[str | None] = mapped_column(Text)
    version: Mapped[str | None] = mapped_column(String(100))
    access_url: Mapped[str | None] = mapped_column(Text)
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON)


class Region(Timestamped):
    __tablename__ = "regions"
    name: Mapped[str] = mapped_column(String(200), index=True)
    region_type: Mapped[str] = mapped_column(String(50))
    state: Mapped[str | None] = mapped_column(String(100))
    district: Mapped[str | None] = mapped_column(String(100))
    geometry_geojson: Mapped[dict[str, Any]] = mapped_column(JSON)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_sources.id"))


class WaterBody(Timestamped):
    __tablename__ = "water_bodies"
    name: Mapped[str | None] = mapped_column(String(200))
    waterbody_type: Mapped[str] = mapped_column(String(50))
    geometry_geojson: Mapped[dict[str, Any]] = mapped_column(JSON)
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_sources.id"))


class MonitoringStation(Timestamped):
    __tablename__ = "monitoring_stations"
    station_code: Mapped[str] = mapped_column(String(100), unique=True)
    name: Mapped[str | None] = mapped_column(String(200))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    aquifer: Mapped[str | None] = mapped_column(String(200))
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_sources.id"))
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON)


class GroundwaterWellCatalogue(Timestamped):
    """KWRIS well directory metadata; no groundwater-level observations implied."""
    __tablename__ = "groundwater_well_catalogue"
    well_number: Mapped[str] = mapped_column(String(100), unique=True)
    location_name: Mapped[str] = mapped_column(String(200))
    well_type: Mapped[str] = mapped_column(String(100))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    taluk: Mapped[str | None] = mapped_column(String(100))
    gram_panchayat: Mapped[str | None] = mapped_column(String(200))
    basin: Mapped[str | None] = mapped_column(String(200))
    sub_basin: Mapped[str | None] = mapped_column(String(200))
    logger_id: Mapped[str | None] = mapped_column(String(100))
    manual_data_availability: Mapped[str | None] = mapped_column(String(100))
    dwlr_data_availability: Mapped[str | None] = mapped_column(String(100))
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("dataset_sources.id"), index=True)
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON)

class HydrometeorologicalStation(Timestamped):
    """Directory entry only; station type codes are preserved without interpretation."""
    __tablename__ = "hydrometeorological_stations"
    station_code: Mapped[str] = mapped_column(String(100), unique=True)
    location_code: Mapped[str] = mapped_column(String(100))
    location_name: Mapped[str] = mapped_column(String(200))
    station_type_code: Mapped[str] = mapped_column(String(50))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    taluk: Mapped[str | None] = mapped_column(String(100))
    basin: Mapped[str | None] = mapped_column(String(200))
    sub_basin: Mapped[str | None] = mapped_column(String(200))
    reported_data_availability: Mapped[str | None] = mapped_column(String(100))
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("dataset_sources.id"), index=True)
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON)

class ObservationBase(Timestamped):
    __abstract__ = True
    source_id: Mapped[int] = mapped_column(ForeignKey("dataset_sources.id"), index=True)
    source_record_identifier: Mapped[str | None] = mapped_column(String(200), index=True)
    observation_date: Mapped[date] = mapped_column(Date, index=True)
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    measurement_type: Mapped[str] = mapped_column(String(100))
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(50))
    method: Mapped[str | None] = mapped_column(Text)
    quality_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    dataset_version: Mapped[str | None] = mapped_column(String(100))
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON)
    is_estimated: Mapped[bool] = mapped_column(default=False)


class SurfaceWaterObservation(ObservationBase):
    __tablename__ = "surface_water_observations"
    water_body_id: Mapped[int | None] = mapped_column(ForeignKey("water_bodies.id"))
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))
    geometry_geojson: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class GroundwaterObservation(ObservationBase):
    __tablename__ = "groundwater_observations"
    station_id: Mapped[int] = mapped_column(ForeignKey("monitoring_stations.id"))
    observation_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    original_timestamp: Mapped[str | None] = mapped_column(String(100))
    timestamp_timezone_status: Mapped[str | None] = mapped_column(String(50))


class RawGroundwaterTelemetry(Timestamped):
    """Uninterpreted telemetry staging; never used by groundwater analysis endpoints."""
    __tablename__ = "raw_groundwater_telemetry"
    source_id: Mapped[int] = mapped_column(ForeignKey("dataset_sources.id"), index=True)
    import_job_id: Mapped[int | None] = mapped_column(ForeignKey("data_import_jobs.id"), index=True)
    station_id: Mapped[int | None] = mapped_column(ForeignKey("monitoring_stations.id"), index=True)
    source_station_identifier: Mapped[str | None] = mapped_column(String(200), index=True)
    source_district: Mapped[str | None] = mapped_column(String(100), index=True)
    original_timestamp: Mapped[str] = mapped_column(String(100))
    timestamp_local: Mapped[datetime | None] = mapped_column(DateTime)
    timestamp_timezone_status: Mapped[str] = mapped_column(String(50), default="unverified")
    original_value: Mapped[float] = mapped_column(Float)
    original_unit_label: Mapped[str] = mapped_column(String(100))
    datum_status: Mapped[str] = mapped_column(String(50), default="unverified")
    quality_status: Mapped[str] = mapped_column(String(100), default="unverified")
    source_row_number: Mapped[int] = mapped_column(Integer)
    record_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)


class RainfallObservation(ObservationBase):
    __tablename__ = "rainfall_observations"
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))
    geometry_geojson: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class DataImportJob(Timestamped):
    __tablename__ = "data_import_jobs"
    source_id: Mapped[int] = mapped_column(ForeignKey("dataset_sources.id"))
    status: Mapped[str] = mapped_column(String(50), default="pending")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    records_read: Mapped[int] = mapped_column(Integer, default=0)
    records_imported: Mapped[int] = mapped_column(Integer, default=0)
    manifest_path: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)


class EnvironmentalAssessment(Timestamped):
    __tablename__ = "environmental_assessments"
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))
    title: Mapped[str] = mapped_column(String(250))
    status: Mapped[str] = mapped_column(String(50), default="draft")
    assessment_period_start: Mapped[date | None] = mapped_column(Date)
    assessment_period_end: Mapped[date | None] = mapped_column(Date)
    narrative: Mapped[str] = mapped_column(Text)
    methodology: Mapped[str] = mapped_column(Text)
    generated_by: Mapped[str] = mapped_column(String(100), default="system")


class AssessmentEvidence(Timestamped):
    __tablename__ = "assessment_evidence"
    assessment_id: Mapped[int] = mapped_column(ForeignKey("environmental_assessments.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("dataset_sources.id"))
    observation_type: Mapped[str] = mapped_column(String(100))
    observation_id: Mapped[int | None] = mapped_column(Integer)
    relevance_note: Mapped[str] = mapped_column(Text)
    source_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON)


class UserProfile(Timestamped):
    __tablename__ = "user_profiles"
    auth_subject: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(50), default="viewer")
    is_active: Mapped[bool] = mapped_column(default=True)


class SavedReport(Timestamped):
    __tablename__ = "saved_reports"
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user_profiles.id"))
    assessment_id: Mapped[int | None] = mapped_column(ForeignKey("environmental_assessments.id"))
    title: Mapped[str] = mapped_column(String(250))
    report_path: Mapped[str | None] = mapped_column(Text)
    parameters: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class AuditLog(Timestamped):
    __tablename__ = "audit_logs"
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user_profiles.id"))
    action: Mapped[str] = mapped_column(String(100))
    entity_type: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON)



