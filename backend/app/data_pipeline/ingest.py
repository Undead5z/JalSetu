from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.data_pipeline.contracts import GroundwaterRecord, ObservationRecord, RainfallRecord, SurfaceWaterRecord
from app.models.entities import DataImportJob, DatasetSource, GroundwaterObservation, MonitoringStation, RainfallObservation, SurfaceWaterObservation


class DuplicateObservationError(ValueError):
    pass


def _existing(db: Session, model: type, source_id: int, record: ObservationRecord) -> bool:
    statement = select(model.id).where(
        model.source_id == source_id,
        model.source_record_identifier == record.source_record_identifier,
        model.observation_date == record.observation_date,
        model.measurement_type == record.measurement_type,
    )
    return db.scalar(statement) is not None


def _fields(record: ObservationRecord) -> dict:
    return {
        "observation_date": record.observation_date,
        "period_start": record.period_start,
        "period_end": record.period_end,
        "measurement_type": record.measurement_type,
        "value": record.value,
        "unit": record.unit,
        "method": record.method,
        "source_record_identifier": record.source_record_identifier,
        "dataset_version": record.dataset_version,
        "quality_metadata": record.quality_metadata,
        "provenance": record.provenance.model_dump(mode="json"),
        "is_estimated": record.is_estimated,
    }


def import_records(db: Session, source: DatasetSource, records: list[ObservationRecord], manifest_path: Path) -> DataImportJob:
    job = DataImportJob(source_id=source.id, status="running", started_at=datetime.now(timezone.utc), manifest_path=str(manifest_path), records_read=len(records))
    db.add(job)
    db.flush()
    imported = 0
    try:
        for record in records:
            if isinstance(record, SurfaceWaterRecord):
                if _existing(db, SurfaceWaterObservation, source.id, record):
                    raise DuplicateObservationError(f"duplicate surface-water record: {record.source_record_identifier} on {record.observation_date}")
                db.add(SurfaceWaterObservation(source_id=source.id, geometry_geojson=_point(record), **_fields(record)))
            elif isinstance(record, GroundwaterRecord):
                station = db.scalar(select(MonitoringStation).where(MonitoringStation.station_code == record.station_code))
                if station is None:
                    station = MonitoringStation(station_code=record.station_code, latitude=record.latitude, longitude=record.longitude, source_id=source.id)
                    db.add(station)
                    db.flush()
                if _existing(db, GroundwaterObservation, source.id, record):
                    raise DuplicateObservationError(f"duplicate groundwater record: {record.source_record_identifier} on {record.observation_date}")
                db.add(GroundwaterObservation(source_id=source.id, station_id=station.id, **_fields(record)))
            elif isinstance(record, RainfallRecord):
                if _existing(db, RainfallObservation, source.id, record):
                    raise DuplicateObservationError(f"duplicate rainfall record: {record.source_record_identifier} on {record.observation_date}")
                db.add(RainfallObservation(source_id=source.id, geometry_geojson=_point(record), **_fields(record)))
            else:
                raise TypeError(f"unsupported record type: {type(record)!r}")
            imported += 1
        job.records_imported = imported
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        job.status = "failed"
        job.error_message = str(exc)
        job.completed_at = datetime.now(timezone.utc)
        db.add(job)
        db.commit()
        raise
    return job


def _point(record: ObservationRecord) -> dict | None:
    if record.latitude is None or record.longitude is None:
        return None
    return {"type": "Point", "coordinates": [record.longitude, record.latitude]}
