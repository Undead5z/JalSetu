"""Streaming preparation of the supplied Karnataka six-hour groundwater telemetry export.

Raw telemetry is deliberately not imported as m_bgl/m_amsl until its datum and
measurement semantics are documented by the source owner.
"""
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.models.entities import DataImportJob, DatasetSource, MonitoringStation, RawGroundwaterTelemetry, Region

DISTRICT_TO_REGION = {"Haveri": "Haveri", "Shivamogga": "Shivamogga", "Shimoga": "Shivamogga", "Udupi": "Udupi", "Uttara Kannada": "Uttara Kannada", "Uttar Kannada": "Uttara Kannada", "North Canara": "Uttara Kannada"}
SOURCE_IDENTIFIER = "karnataka-gw-telemetry-6-hourly-user-supplied-2021-2025"
REQUIRED_COLUMNS = {"Station", "Agency", "State", "District LGD Code", "District", "Latitude", "Longitude", "RL_MSL", "Data Acquisition Time", "Groundwater Level Telemetry 6 Hourly (meter)"}


def prepare_and_import_stations(db: Session, source_path: Path, output_directory: Path) -> dict:
    output_directory.mkdir(parents=True, exist_ok=True)
    checksum = _sha256(source_path)
    stations: dict[tuple[str, str, str, str], dict] = {}
    counts = Counter()
    date_ranges: dict[str, list[datetime | None]] = {district: [None, None] for district in set(DISTRICT_TO_REGION.values())}
    audit_path = output_directory / "karnataka_groundwater_rejected_records.csv"
    with source_path.open("r", encoding="utf-8-sig", newline="") as input_file, audit_path.open("w", encoding="utf-8", newline="") as audit_file:
        reader = csv.DictReader(input_file)
        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            missing = sorted(REQUIRED_COLUMNS - set(reader.fieldnames or []))
            raise ValueError(f"Telemetry CSV is missing required columns: {missing}")
        audit = csv.DictWriter(audit_file, fieldnames=["source_row", "district", "station", "timestamp", "reason"])
        audit.writeheader()
        for row_number, row in enumerate(reader, start=2):
            counts["source_rows"] += 1
            canonical = DISTRICT_TO_REGION.get((row.get("District") or "").strip())
            if canonical is None:
                continue
            counts[f"matched_{canonical}"] += 1
            station, latitude, longitude = (row.get("Station") or "").strip(), (row.get("Latitude") or "").strip(), (row.get("Longitude") or "").strip()
            timestamp = (row.get("Data Acquisition Time") or "").strip()
            raw_value = (row.get("Groundwater Level Telemetry 6 Hourly (meter)") or "").strip()
            try:
                observed_at = datetime.strptime(timestamp, "%d-%m-%Y %H:%M")
                value = float(raw_value)
                if not math.isfinite(value):
                    raise ValueError("non-finite raw meter value")
                lat, lon = float(latitude), float(longitude)
                if not station or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError("missing or invalid station coordinates")
            except ValueError as error:
                counts["rejected_records"] += 1
                counts[f"rejected_{canonical}"] += 1
                audit.writerow({"source_row": row_number, "district": row.get("District"), "station": station, "timestamp": timestamp, "reason": str(error)})
                continue
            counts["coordinate_complete_raw_records"] += 1
            counts[f"coordinate_complete_{canonical}"] += 1
            low, high = date_ranges[canonical]
            date_ranges[canonical] = [observed_at if low is None or observed_at < low else low, observed_at if high is None or observed_at > high else high]
            key = (canonical, station, f"{lat:.8f}", f"{lon:.8f}")
            stations.setdefault(key, {"station_code": _station_code(canonical, station, lat, lon), "name": station, "latitude": lat, "longitude": lon, "region_name": canonical, "source_metadata": {"source_district_label": row.get("District"), "district_lgd_code": row.get("District LGD Code"), "agency": row.get("Agency"), "rl_msl_raw": row.get("RL_MSL") or None}})
    source = _upsert_source(db, source_path, checksum)
    region_ids = {region.district: region.id for region in db.scalars(select(Region).where(Region.region_type == "district", Region.state == "Karnataka")).all()}
    missing_regions = sorted(set(DISTRICT_TO_REGION.values()) - set(region_ids))
    if missing_regions:
        raise ValueError(f"Required district regions are not imported: {missing_regions}")
    created = updated = unchanged = 0
    for station in stations.values():
        existing = db.scalar(select(MonitoringStation).where(MonitoringStation.station_code == station["station_code"]))
        values = {key: value for key, value in station.items() if key != "region_name"}
        values.update({"region_id": region_ids[station["region_name"]], "source_id": source.id, "aquifer": None})
        if existing is None:
            db.add(MonitoringStation(**values)); created += 1
        elif all(getattr(existing, field) == value for field, value in values.items()):
            unchanged += 1
        else:
            for field, value in values.items(): setattr(existing, field, value)
            updated += 1
    db.commit()
    serialised_ranges = {district: [item.isoformat(sep=" ") if item else None for item in value] for district, value in date_ranges.items()}
    summary = {"source_file": source_path.name, "sha256": checksum, "format": "CSV", "columns": sorted(REQUIRED_COLUMNS), "source_rows_examined": counts["source_rows"], "district_counts": {district: {"matched": counts[f"matched_{district}"], "coordinate_complete_raw_records": counts[f"coordinate_complete_{district}"], "rejected_missing_or_invalid_station_metadata": counts[f"rejected_{district}"], "stations": sum(1 for station in stations.values() if station["region_name"] == district), "raw_timestamp_range_for_coordinate_complete_records": serialised_ranges[district]} for district in sorted(set(DISTRICT_TO_REGION.values()))}, "rejected_records": counts["rejected_records"], "raw_observations_imported": 0, "raw_observation_import_blocker": "The source labels readings only as meter and supplies no documented datum/measurement semantics. The existing validated groundwater contract accepts only m_bgl or m_amsl and stores dates, not six-hour timestamps.", "stations_created": created, "stations_updated": updated, "stations_unchanged": unchanged}
    (output_directory / "karnataka_groundwater_import_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def stage_raw_telemetry(db: Session, source_path: Path, batch_size: int = 1000) -> dict:
    """Stream all target rows into uninterpreted staging without assigning a datum or timezone."""
    checksum = _sha256(source_path)
    source = _upsert_source(db, source_path, checksum)
    stations = {(station.region_id, station.name, round(station.latitude, 8), round(station.longitude, 8)): station.id for station in db.scalars(select(MonitoringStation).where(MonitoringStation.source_id == source.id)).all()}
    regions = {region.district: region.id for region in db.scalars(select(Region).where(Region.region_type == "district", Region.state == "Karnataka")).all()}
    job = DataImportJob(source_id=source.id, status="running", started_at=datetime.now(timezone.utc), manifest_path="data/manifests/karnataka_gw_telemetry_6_hourly_user_supplied.json")
    db.add(job); db.flush()
    batch: list[dict] = []
    counters = Counter()
    with source_path.open("r", encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            raise ValueError("Telemetry CSV headers changed after station preparation")
        for row_number, row in enumerate(reader, start=2):
            canonical = DISTRICT_TO_REGION.get((row.get("District") or "").strip())
            if canonical is None:
                continue
            counters["target_rows"] += 1
            station_name = (row.get("Station") or "").strip() or None
            timestamp = (row.get("Data Acquisition Time") or "").strip()
            raw_value = (row.get("Groundwater Level Telemetry 6 Hourly (meter)") or "").strip()
            try:
                value = float(raw_value)
                timestamp_local = datetime.strptime(timestamp, "%d-%m-%Y %H:%M")
                if not math.isfinite(value): raise ValueError("non-finite value")
            except ValueError:
                counters["invalid_value_or_timestamp"] += 1
                continue
            station_id = None
            quality_status = "missing_station_coordinates"
            try:
                lat, lon = float((row.get("Latitude") or "").strip()), float((row.get("Longitude") or "").strip())
                if not (-90 <= lat <= 90 and -180 <= lon <= 180): raise ValueError("out of range")
                station_id = stations.get((regions[canonical], station_name, round(lat, 8), round(lon, 8)))
                quality_status = "coordinate_matched_station" if station_id else "coordinate_present_station_unmatched"
            except ValueError:
                lat = lon = None
            record_hash = hashlib.sha256(f"{source.id}|{canonical}|{station_name}|{timestamp}|{raw_value}|{lat}|{lon}".encode()).hexdigest()
            batch.append({"source_id": source.id, "import_job_id": job.id, "station_id": station_id, "source_station_identifier": station_name, "source_district": canonical, "original_timestamp": timestamp, "timestamp_local": timestamp_local, "timestamp_timezone_status": "unverified", "original_value": value, "original_unit_label": "meter", "datum_status": "unverified", "quality_status": quality_status, "source_row_number": row_number, "record_hash": record_hash})
            counters[quality_status] += 1
            if len(batch) >= batch_size:
                result = db.execute(insert(RawGroundwaterTelemetry).values(batch).on_conflict_do_nothing(index_elements=["record_hash"]))
                counters["inserted"] += result.rowcount or 0; batch.clear()
        if batch:
            result = db.execute(insert(RawGroundwaterTelemetry).values(batch).on_conflict_do_nothing(index_elements=["record_hash"]))
            counters["inserted"] += result.rowcount or 0
    job.records_read = counters["target_rows"]
    job.records_imported = counters["inserted"]
    job.status = "completed"; job.completed_at = datetime.now(timezone.utc)
    db.commit()
    return dict(counters) | {"job_id": job.id}


def _station_code(district: str, name: str, latitude: float, longitude: float) -> str:
    slug = re.sub(r"[^A-Z0-9]+", "-", name.upper()).strip("-")[:45]
    return f"KAGW-{district[:3].upper()}-{slug}-{latitude:.5f}-{longitude:.5f}"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""): digest.update(chunk)
    return digest.hexdigest()


def _upsert_source(db: Session, path: Path, checksum: str) -> DatasetSource:
    source = db.scalar(select(DatasetSource).where(DatasetSource.source_identifier == SOURCE_IDENTIFIER))
    metadata = {"source_type": "user_supplied_telemetry_csv", "original_file": path.name, "sha256": checksum, "agency_column_value": "Karnataka GW", "temporal_label": "2021-2025", "raw_measurement_header": "Groundwater Level Telemetry 6 Hourly (meter)", "measurement_semantics": "unverified", "datum": "unverified", "license": "not supplied", "source_url": "not supplied"}
    if source is None:
        source = DatasetSource(name="Karnataka groundwater telemetry six-hourly (user supplied)", source_identifier=SOURCE_IDENTIFIER, provider="Karnataka GW (as supplied in CSV)", license=None, version="2021-2025", access_url=None, source_metadata=metadata)
        db.add(source); db.flush()
    else: source.source_metadata = metadata
    return source
