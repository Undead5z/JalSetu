# Data pipeline

The pipeline only accepts approved, provenance-complete CSV exports. It does not download opaque data automatically, generate satellite results, or use demo values.

## Storage contract

- `data/raw/` — original approved files copied verbatim by the CLI; ignored by Git.
- `data/processed/` — future reproducible derivative outputs; ignored by Git.
- `data/manifests/` — reviewed source metadata committed as machine-readable JSON.

## CSV contract

All source adapters require `observation_date`, `measurement_type`, `value`, `unit`, `method`, and a JSON `provenance` field. `provenance` must contain `source_url`, `citation`, `original_file`, and `retrieved_at`. Optional `quality_metadata` is JSON.

Groundwater records additionally require `station_code`, `latitude`, and `longitude`; only `m_bgl` and `m_amsl` are accepted. Rainfall accepts only `mm`. Surface-water accepts `percent`, `km2`, `ha`, or `class`.

## Import an approved file

```powershell
cd backend
python -m app.data_pipeline.cli groundwater cgwb_india_wris.json C:\approved\cgwb_export.csv
```

Replace `groundwater` and the manifest with `surface-water` / `jrc_global_surface_water.json` or `rainfall` / `chirps_v2.json` as applicable. Run `alembic upgrade head` first.

The importer copies the input to `data/raw/`, validates every row, registers/updates the `DatasetSource` manifest, records a `DataImportJob`, rejects duplicate source/date/measurement records, and writes observations only on success. The import is intentionally blocked by validation rather than guessing missing provenance, coordinates, dates, units, or processing methods.
