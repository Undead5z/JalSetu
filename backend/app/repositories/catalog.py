from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import DatasetSource, GroundwaterObservation, GroundwaterWellCatalogue, HydrometeorologicalStation, MonitoringStation, RainfallObservation, Region, SurfaceWaterObservation, WaterBody


def all_rows(db: Session, model: type) -> list:
    return list(db.scalars(select(model).order_by(model.id)).all())


def serialize(model: object, fields: tuple[str, ...]) -> dict:
    data = {field: getattr(model, field) for field in fields}
    return {key: value.isoformat() if hasattr(value, "isoformat") else value for key, value in data.items()}


def regions(db: Session) -> list[dict]:
    return [serialize(row, ("id", "name", "region_type", "state", "district", "geometry_geojson", "source_id")) for row in all_rows(db, Region)]


def water_bodies(db: Session) -> list[dict]:
    return [serialize(row, ("id", "name", "waterbody_type", "geometry_geojson", "region_id", "source_id")) for row in all_rows(db, WaterBody)]


def stations(db: Session) -> list[dict]:
    return [serialize(row, ("id", "station_code", "name", "latitude", "longitude", "aquifer", "region_id", "source_id", "source_metadata")) for row in all_rows(db, MonitoringStation)]


def groundwater_well_catalogue(db: Session) -> list[dict]:
    fields = ("id", "well_number", "location_name", "well_type", "latitude", "longitude", "taluk", "gram_panchayat", "basin", "sub_basin", "logger_id", "manual_data_availability", "dwlr_data_availability", "region_id", "source_id", "source_metadata")
    return [serialize(row, fields) for row in all_rows(db, GroundwaterWellCatalogue)]


def hydrometeorological_stations(db: Session) -> list[dict]:
    fields = ("id", "station_code", "location_code", "location_name", "station_type_code", "latitude", "longitude", "taluk", "basin", "sub_basin", "reported_data_availability", "region_id", "source_id", "source_metadata")
    return [serialize(row, fields) for row in all_rows(db, HydrometeorologicalStation)]


def datasets(db: Session) -> list[dict]:
    return [serialize(row, ("id", "name", "source_identifier", "provider", "license", "version", "access_url", "source_metadata")) for row in all_rows(db, DatasetSource)]


def observations(db: Session, kind: str) -> list[dict]:
    model = {"surface-water": SurfaceWaterObservation, "groundwater": GroundwaterObservation, "rainfall": RainfallObservation}[kind]
    common = ("id", "source_id", "source_record_identifier", "observation_date", "period_start", "period_end", "measurement_type", "value", "unit", "method", "quality_metadata", "dataset_version", "provenance", "is_estimated")
    specific = {
        "surface-water": ("water_body_id", "region_id", "geometry_geojson"),
        "groundwater": ("station_id",),
        "rainfall": ("region_id", "geometry_geojson"),
    }[kind]
    return [serialize(row, common + specific) for row in all_rows(db, model)]
