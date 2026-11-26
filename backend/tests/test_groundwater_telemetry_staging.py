from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.data_pipeline.groundwater_telemetry import stage_raw_telemetry
from app.db.base import Base
from app.models.entities import DatasetSource, MonitoringStation, RawGroundwaterTelemetry, Region


def test_raw_telemetry_preserves_timestamp_and_does_not_create_validated_observation(tmp_path: Path):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    source = DatasetSource(name="source", source_identifier="karnataka-gw-telemetry-6-hourly-user-supplied-2021-2025", provider="Karnataka GW", license=None, version=None, access_url=None, source_metadata={})
    region = Region(name="Haveri", region_type="district", state="Karnataka", district="Haveri", geometry_geojson={})
    session.add_all([source, region]); session.flush()
    station = MonitoringStation(station_code="KAGW-HAV-TEST-14.00000-75.00000", name="Test", latitude=14.0, longitude=75.0, aquifer=None, region_id=region.id, source_id=source.id, source_metadata={})
    session.add(station); session.commit()
    csv_path = tmp_path / "telemetry.csv"
    csv_path.write_text("Station,Agency,State,District LGD Code,District,Latitude,Longitude,RL_MSL,Data Acquisition Time,Groundwater Level Telemetry 6 Hourly (meter)\nTest,Karnataka GW,Karnataka,1,Haveri,14,75,,01-01-2024 06:00,-7.2\nNoCoords,Karnataka GW,Karnataka,1,Haveri,,,,01-01-2024 12:00,-8.0\n", encoding="utf-8")
    first = stage_raw_telemetry(session, csv_path, batch_size=1)
    second = stage_raw_telemetry(session, csv_path, batch_size=1)
    records = session.query(RawGroundwaterTelemetry).order_by(RawGroundwaterTelemetry.source_row_number).all()
    assert first["inserted"] == 2 and second["inserted"] == 0
    assert records[0].original_timestamp == "01-01-2024 06:00"
    assert records[0].timestamp_local.hour == 6
    assert records[0].timestamp_timezone_status == "unverified"
    assert records[0].datum_status == "unverified" and records[0].station_id == station.id
    assert records[1].station_id is None and records[1].quality_status == "missing_station_coordinates"
