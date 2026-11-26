"""Memory-bounded CHIRPS annual district extraction using grid-cell centres and cosine-latitude weights."""
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import xarray as xr
from shapely import contains_xy
from shapely.geometry import shape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import DatasetSource, RainfallObservation, Region

SOURCE_IDENTIFIER = "chirps-v3-annual-user-supplied"
DISTRICTS = ("Haveri", "Shivamogga", "Udupi", "Uttara Kannada")
YEARS = (2021, 2022, 2023, 2024, 2025)


def import_chirps_annual(db: Session, netcdf_path: Path, boundary_path: Path) -> dict:
    boundaries = _boundaries(boundary_path)
    extracted, metadata = _extract(netcdf_path, boundaries)
    if len(extracted) != 20:
        raise ValueError("CHIRPS extraction did not produce all four districts for all five target years")
    source = _source(db, netcdf_path, metadata)
    regions = {row.district: row.id for row in db.scalars(select(Region).where(Region.region_type == "district", Region.state == "Karnataka")).all()}
    if set(DISTRICTS) - regions.keys(): raise ValueError("Target district regions are not imported")
    created = unchanged = 0
    for record in extracted:
        existing = db.scalar(select(RainfallObservation).where(RainfallObservation.source_id == source.id, RainfallObservation.region_id == regions[record["district"]], RainfallObservation.observation_date == date(record["year"], 1, 1), RainfallObservation.measurement_type == "annual_precipitation"))
        fields = {"region_id": regions[record["district"]], "observation_date": date(record["year"], 1, 1), "period_start": date(record["year"], 1, 1), "period_end": date(record["year"], 12, 31), "measurement_type": "annual_precipitation", "value": record["value"], "unit": metadata["units"], "method": "Area-weighted mean of CHIRPS grid-cell centres inside district polygon; weights=cos(latitude).", "source_record_identifier": f"{record['district']}-{record['year']}", "dataset_version": "3.0", "quality_metadata": {"valid_cell_coverage_percent": record["coverage"], "valid_cells": record["valid_cells"], "polygon_cells": record["polygon_cells"], "aggregation": "cosine-latitude area-weighted mean", "temporal_resolution": "annual"}, "provenance": {"source_url": "https://data.chc.ucsb.edu/products/CHIRPS-3.0/", "citation": "CHIRPS Version 3.0 annual product; UCSB Climate Hazards Center.", "original_file": netcdf_path.name, "retrieved_at": None}, "is_estimated": True, "geometry_geojson": boundaries[record["district"]]}
        if existing is None:
            db.add(RainfallObservation(source_id=source.id, **fields)); created += 1
        else: unchanged += 1
    db.commit()
    return {"created": created, "unchanged": unchanged, "records": extracted, "metadata": metadata}


def _boundaries(path: Path) -> dict[str, dict]:
    document = json.loads(path.read_text())
    if document.get("crs", {}).get("properties", {}).get("name") != "urn:ogc:def:crs:OGC:1.3:CRS84": raise ValueError("Boundaries must use CRS84")
    result = {feature["properties"]["district"]: feature["geometry"] for feature in document["features"] if feature["properties"].get("district") in DISTRICTS}
    if set(result) != set(DISTRICTS) or any(not shape(geometry).is_valid for geometry in result.values()): raise ValueError("Required district geometry missing or invalid")
    return result


def _extract(path: Path, boundaries: dict[str, dict]) -> tuple[list[dict], dict]:
    with xr.open_dataset(path, engine="h5netcdf") as dataset:
        if "precip" not in dataset or dataset["precip"].attrs.get("units") != "mm/year" or dataset["precip"].attrs.get("time_step") != "year": raise ValueError("CHIRPS precip annual mm/year semantics were not verified")
        rain = dataset["precip"].sel(time=[f"{year}-01-01" for year in YEARS])
        minx, miny, maxx, maxy = np.array([shape(geometry).bounds for geometry in boundaries.values()]).reshape(-1, 4).T
        subset = rain.sel(latitude=slice(float(min(miny)), float(max(maxy))), longitude=slice(float(min(minx)), float(max(maxx)))).load()
        latitudes, longitudes = subset.latitude.values, subset.longitude.values
        grid_lon, grid_lat = np.meshgrid(longitudes, latitudes)
        output = []
        for district, geometry in boundaries.items():
            mask = contains_xy(shape(geometry), grid_lon, grid_lat)
            cells = int(mask.sum())
            if not cells: raise ValueError(f"No CHIRPS grid cells within {district}")
            weights = np.cos(np.deg2rad(grid_lat[mask]))
            for index, year in enumerate(YEARS):
                values = subset.isel(time=index).values[mask]
                valid = np.isfinite(values)
                if not valid.any(): raise ValueError(f"No valid CHIRPS cells for {district} {year}")
                output.append({"district": district, "year": year, "value": float(np.average(values[valid], weights=weights[valid])), "valid_cells": int(valid.sum()), "polygon_cells": cells, "coverage": round(100 * int(valid.sum()) / cells, 2)})
        metadata = {"units": rain.attrs["units"], "time_step": rain.attrs["time_step"], "fill_value": str(rain.encoding.get("_FillValue")), "aggregation": "grid-cell centre polygon mask with cosine(latitude) weights", "crs": "latitude/longitude degrees_north/degrees_east"}
    return output, metadata


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _source(db: Session, path: Path, metadata: dict) -> DatasetSource:
    source = db.scalar(select(DatasetSource).where(DatasetSource.source_identifier == SOURCE_IDENTIFIER))
    info = {"original_file": path.name, "sha256": _sha256(path), "coverage": "CHIRPS global 0.05 degree grid; extracted four Karnataka districts", "metadata": metadata, "years": YEARS}
    if source is None:
        source = DatasetSource(name="CHIRPS Version 3.0 annual precipitation", source_identifier=SOURCE_IDENTIFIER, provider="UCSB Climate Hazards Center", license=None, version="3.0", access_url="https://data.chc.ucsb.edu/products/CHIRPS-3.0/", source_metadata=info); db.add(source); db.flush()
    else: source.source_metadata = info
    return source
