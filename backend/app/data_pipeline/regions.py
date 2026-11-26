"""Validated, idempotent import of user-supplied administrative boundary GeoJSON."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from shapely.geometry import shape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import DatasetSource, Region

EXPECTED_CRS = "urn:ogc:def:crs:OGC:1.3:CRS84"
EXPECTED_DISTRICTS = frozenset({"Uttara Kannada", "Shivamogga", "Udupi", "Haveri"})
SOURCE_IDENTIFIER = "kgis-karnataka-district-boundaries-user-supplied-2020"


@dataclass(frozen=True)
class RegionImportResult:
    created: int
    updated: int
    unchanged: int
    source_id: int


def import_karnataka_district_boundaries(db: Session, source_path: Path) -> RegionImportResult:
    """Import the reviewed four-district boundary file without asserting current boundary status."""
    document_bytes = source_path.read_bytes()
    document = json.loads(document_bytes)
    features = _validated_features(document)
    checksum = hashlib.sha256(document_bytes).hexdigest()
    source = _upsert_source(db, source_path, checksum)
    created = updated = unchanged = 0
    for feature in features:
        district = feature["properties"]["district"]
        geometry = feature["geometry"]
        existing = db.scalar(select(Region).where(Region.region_type == "district", Region.state == "Karnataka", Region.district == district, Region.source_id == source.id))
        if existing is None:
            db.add(Region(name=district, region_type="district", state="Karnataka", district=district, geometry_geojson=geometry, source_id=source.id))
            created += 1
        elif existing.geometry_geojson != geometry:
            existing.name = district
            existing.geometry_geojson = geometry
            updated += 1
        else:
            unchanged += 1
    db.commit()
    return RegionImportResult(created=created, updated=updated, unchanged=unchanged, source_id=source.id)


def _validated_features(document: object) -> list[dict]:
    if not isinstance(document, dict) or document.get("type") != "FeatureCollection":
        raise ValueError("Boundary input must be a GeoJSON FeatureCollection")
    crs_name = document.get("crs", {}).get("properties", {}).get("name")
    if crs_name != EXPECTED_CRS:
        raise ValueError(f"Boundary CRS must be {EXPECTED_CRS}; received {crs_name!r}")
    features = document.get("features")
    if not isinstance(features, list) or len(features) != len(EXPECTED_DISTRICTS):
        raise ValueError("Boundary input must contain exactly four reviewed district features")
    names: set[str] = set()
    validated: list[dict] = []
    for feature in features:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError("Every boundary item must be a GeoJSON Feature")
        properties, geometry = feature.get("properties"), feature.get("geometry")
        if not isinstance(properties, dict) or not isinstance(geometry, dict):
            raise ValueError("Every boundary feature requires properties and geometry")
        district = properties.get("district")
        if district not in EXPECTED_DISTRICTS or district in names:
            raise ValueError(f"Unexpected or duplicate district: {district!r}")
        if properties.get("state") != "Karnataka":
            raise ValueError(f"District {district!r} must declare state Karnataka")
        if not isinstance(properties.get("source"), str) or "KGIS" not in properties["source"] or "2020" not in properties["source"]:
            raise ValueError(f"District {district!r} is missing required KGIS 2020 provenance text")
        parsed = shape(geometry)
        if parsed.geom_type not in {"Polygon", "MultiPolygon"} or parsed.is_empty or not parsed.is_valid:
            raise ValueError(f"District {district!r} has invalid Polygon or MultiPolygon geometry")
        min_x, min_y, max_x, max_y = parsed.bounds
        if not (-180 <= min_x <= max_x <= 180 and -90 <= min_y <= max_y <= 90):
            raise ValueError(f"District {district!r} geometry is outside CRS84 longitude/latitude bounds")
        names.add(district)
        validated.append({"properties": properties, "geometry": geometry})
    if names != EXPECTED_DISTRICTS:
        raise ValueError("Boundary districts do not match the reviewed four-district set")
    return validated


def _upsert_source(db: Session, source_path: Path, checksum: str) -> DatasetSource:
    source = db.scalar(select(DatasetSource).where(DatasetSource.source_identifier == SOURCE_IDENTIFIER))
    metadata = {"source_type": "user_supplied_boundary", "original_file": source_path.name, "sha256": checksum, "crs": EXPECTED_CRS, "boundary_date": "2020-12-09", "administrative_currency": "not_verified", "notes": "KGIS boundary data supplied by user; not evidence of current administrative boundaries."}
    if source is None:
        source = DatasetSource(name="KGIS Karnataka district boundaries (user supplied, 2020)", source_identifier=SOURCE_IDENTIFIER, provider="KGIS (user-supplied file)", license=None, version="2020-12-09", access_url=None, source_metadata=metadata)
        db.add(source)
        db.flush()
    else:
        source.source_metadata = metadata
    return source
