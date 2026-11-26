# Data setup

JalSetu deliberately excludes downloaded scientific data, generated overlay products, caches, and local SQLite databases from source control. This document describes the expected local layout; it does not grant redistribution rights.

## Required inputs

| Dataset | Expected location | Version / period | Use |
|---|---|---|---|
| JRC Global Surface Water monthly history GeoTIFF | `data/raw/surface_water/jrc_gsw_v15/monthly_history/` | v1.5, pilot months | district detected-water and overlays |
| CHIRPS NetCDF | `data/raw/rainfall/chirps_v3/` and `monthly/` | v3.0 | annual/monthly precipitation |
| Pilot boundaries GeoJSON | `data/raw/boundaries/jalsetu_four_district_boundaries.geojson` | four districts | masking and maps |
| Karnataka groundwater telemetry export | `data/raw/groundwater/` | source-provided | raw telemetry staging only |
| KWRIS well and hydrometeorological catalogues | `data/raw/groundwater/` | source-provided | infrastructure metadata |

Acquire JRC from the [Global Surface Water Explorer](https://global-surface-water.appspot.com/) and CHIRPS from the [Climate Hazards Center](https://www.chc.ucsb.edu/data/chirps). Obtain Karnataka/KWRIS material only from approved official channels. Review each provider's terms before copying or publishing data.

## Local initialization

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
$env:PYTHONPATH='.'
alembic upgrade head
```

A new database has schema only. Ingestion requires approved source manifests and provenance fields. Use the pipeline instructions in `docs/data-pipeline.md`; do not infer field mappings from filenames.

## Overlay generation

After raw JRC monthly history files and boundaries are present:

```powershell
cd backend
.\.venv\Scripts\python.exe data_pipeline\generate_jrc_overlays.py
```

This writes display-only PNGs and `data/generated/jrc_overlays/manifest.json`. They are excluded from Git and can be regenerated. Common-footprint cache files are generated only by compatible comparison requests and are also excluded.

## Validation and expected pilot inventory

Validate source identifiers, date ranges, units, duplicate periods, geometry, coverage metadata, and provenance before publication. The project audit records 144 monthly surface-water observations, 240 monthly rainfall observations, 20 annual rainfall observations, 59 telemetry stations, 685 well-directory records, and 203 hydrometeorological station records. Catalogue counts do not imply compatible groundwater-level measurements; no validated groundwater trend should be inferred from raw telemetry staging.
