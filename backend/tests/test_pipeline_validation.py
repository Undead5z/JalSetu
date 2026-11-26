from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.data_pipeline.contracts import GroundwaterRecord, RainfallRecord, SurfaceWaterRecord
from app.data_pipeline.ingest import DuplicateObservationError, import_records
from app.db.base import Base
import app.models  # noqa: F401
from app.models.entities import DatasetSource


PROVENANCE = {"source_url": "https://example.org/source", "citation": "Authoritative source citation", "original_file": "approved.csv", "retrieved_at": datetime(2024, 1, 1, tzinfo=timezone.utc)}


def surface_payload(**overrides):
    payload = {"observation_date": "2024-01-01", "measurement_type": "water_occurrence", "value": 30.0, "unit": "percent", "method": "approved zonal statistic", "source_record_identifier": "record-1", "provenance": PROVENANCE}
    payload.update(overrides)
    return payload


def test_rejects_invalid_coordinates():
    with pytest.raises(ValidationError, match="latitude"):
        GroundwaterRecord.model_validate(surface_payload(record_type="groundwater", station_code="KAR-1", latitude=91, longitude=77, unit="m_bgl"))


def test_rejects_invalid_date_period_and_unit():
    with pytest.raises(ValidationError):
        SurfaceWaterRecord.model_validate(surface_payload(observation_date="not-a-date"))
    with pytest.raises(ValidationError, match="period_end"):
        SurfaceWaterRecord.model_validate(surface_payload(period_start="2024-02-01", period_end="2024-01-01"))
    with pytest.raises(ValidationError, match="rainfall unit"):
        RainfallRecord.model_validate(surface_payload(record_type="rainfall", unit="cm"))


def test_rejects_missing_provenance():
    payload = surface_payload()
    del payload["provenance"]
    with pytest.raises(ValidationError, match="provenance"):
        SurfaceWaterRecord.model_validate(payload)


def test_rejects_duplicate_records():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    record = SurfaceWaterRecord.model_validate(surface_payload())
    with Session(engine) as db:
        source = DatasetSource(name="Test source", source_identifier="test-source", provider="Test")
        db.add(source)
        db.commit()
        import_records(db, source, [record], manifest_path=__file__)
        with pytest.raises(DuplicateObservationError):
            import_records(db, source, [record], manifest_path=__file__)
