import csv
import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import DatasetSource, HydrometeorologicalStation, Region

SOURCE_IDENTIFIER = "kwris-four-district-station-directory-user-supplied"
DISTRICTS = {"Uttara Kannada", "Shivamogga", "Haveri", "Udupi"}
REQUIRED = {"station_code", "location_code", "location_name", "district", "taluk", "basin", "sub_basin", "latitude", "longitude", "station_type_code", "reported_data_availability"}


def import_kwris_catalogue(db: Session, path: Path) -> dict:
    source = _source(db, path)
    regions = {row.district: row.id for row in db.scalars(select(Region).where(Region.region_type == "district", Region.state == "Karnataka")).all()}
    if DISTRICTS - regions.keys(): raise ValueError(f"Missing imported regions: {sorted(DISTRICTS - regions.keys())}")
    created = updated = unchanged = rejected = 0
    seen: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not REQUIRED.issubset(reader.fieldnames): raise ValueError(f"Missing columns: {sorted(REQUIRED - set(reader.fieldnames or []))}")
        for number, row in enumerate(reader, start=2):
            try:
                code = row["station_code"].strip(); district = row["district"].strip(); lat = float(row["latitude"]); lon = float(row["longitude"])
                if not code or code in seen or district not in DISTRICTS or not (-90 <= lat <= 90 and -180 <= lon <= 180): raise ValueError
                if not all(row[column].strip() for column in REQUIRED): raise ValueError
            except (KeyError, ValueError): rejected += 1; continue
            seen.add(code)
            values = {"location_code": row["location_code"].strip(), "location_name": row["location_name"].strip(), "station_type_code": row["station_type_code"].strip(), "latitude": lat, "longitude": lon, "taluk": row["taluk"].strip(), "basin": row["basin"].strip(), "sub_basin": row["sub_basin"].strip(), "reported_data_availability": row["reported_data_availability"].strip(), "region_id": regions[district], "source_id": source.id, "source_metadata": {"source_district": district, "source_row_number": number, "station_type_definition": "unverified"}}
            existing = db.scalar(select(HydrometeorologicalStation).where(HydrometeorologicalStation.station_code == code))
            if existing is None: db.add(HydrometeorologicalStation(station_code=code, **values)); created += 1
            elif all(getattr(existing, key) == value for key, value in values.items()): unchanged += 1
            else:
                for key, value in values.items(): setattr(existing, key, value)
                updated += 1
    db.commit()
    return {"created": created, "updated": updated, "unchanged": unchanged, "rejected": rejected}


def _source(db: Session, path: Path) -> DatasetSource:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    source = db.scalar(select(DatasetSource).where(DatasetSource.source_identifier == SOURCE_IDENTIFIER))
    metadata = {"original_file": path.name, "sha256": digest, "source_type": "user_supplied_station_directory", "retrieval_url": "unresolved", "extraction_date": "unresolved", "license": "unresolved", "station_type_codes": ["SRG", "ARG", "FCS"], "station_type_definitions": "unverified"}
    if source is None:
        source = DatasetSource(name="KWRIS four-district station directory (user supplied)", source_identifier=SOURCE_IDENTIFIER, provider="Government of Karnataka Water Resources Department / ACIWRM / KSWIC (user-supplied association)", license=None, version=None, access_url=None, source_metadata=metadata); db.add(source); db.flush()
    else: source.source_metadata = metadata
    return source
