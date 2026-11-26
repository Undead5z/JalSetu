# JalSetu — Aqua Intelligence

**Auditore Vanguard** · *Evidence Before Interpretation*

JalSetu is an evidence-based environmental intelligence platform for four Karnataka pilot districts. It brings satellite-derived detected surface water, CHIRPS rainfall, groundwater monitoring infrastructure, provenance-aware processing, and AI-assisted interpretation into one reviewable workflow.

## Demonstration materials

- [Project presentation (PPTX)](Project%20Presentation/JalSetu_PPT.pptx)
- [Project presentation (PDF)](Project%20Presentation/JalSetu_PPT.pdf)
- [Sample evidence report](Project%20Presentation/Sample%20Report.pdf)
- The demonstration video is intentionally not tracked: `Project Presentation/JalSetu_Demo.mp4` is 240.97 MiB, above GitHub's 100 MiB file limit. Host it externally before adding a link.

## Problem and approach

Environmental evidence is fragmented across incompatible formats, dates, spatial supports, and observation coverage. JalSetu validates inputs, masks and aggregates district observations, preserves missingness, compares compatible periods, screens coverage before correlation, and produces evidence reports. It does not turn incomplete observations into diagnoses or predictions.

### Implemented capabilities

- Interactive district dashboard for **Haveri, Shivamogga, Udupi, and Uttara Kannada**.
- JRC Global Surface Water v1.5 classified overlays, historical detected-water comparisons, and cached common-valid-pixel comparisons.
- Monthly, annual, and seasonal CHIRPS v3.0 rainfall analysis.
- Groundwater telemetry, KWRIS well-directory, and hydrometeorological-station exploration. Catalogue records are not groundwater-level measurements.
- Water Intelligence temporal alignment, same-month references, coverage-screened Pearson correlation, and deterministic/Gemini-assisted evidence interpretation.
- Server-generated ReportLab evidence reports with maps, overlays, charts, and source context.
- Optional Supabase authentication; backend-controlled roles and owner-scoped saved-report endpoints.

The current UI does not yet provide a complete Save-to-My-Reports workflow; public PDF download remains available.

## Dataset and implementation status

The project audit records the following processed pilot inventory: 4 districts; 404 environmental observations (144 monthly surface-water, 240 monthly rainfall, 20 annual rainfall); 156 generated overlays; 59 groundwater telemetry stations; 685 KWRIS well-directory records; 203 hydrometeorological station records; and 144 matched district-month rainfall/surface-water periods. The 947 station/well total is infrastructure metadata, not validated groundwater readings. Raw files and local SQLite records are intentionally excluded from Git; reproduce them with [DATA_SETUP.md](DATA_SETUP.md).

## Architecture

```mermaid
flowchart LR
  A[Raw scientific datasets] --> B[Python validation and ingestion]
  B --> C[SQLite observations and provenance]
  B --> D[Geospatial overlays and comparison cache]
  C --> E[FastAPI analysis and report APIs]
  D --> E
  E --> F[React / TypeScript application]
  E --> G[Gemini evidence interpretation]
  E --> H[PDF evidence reports]
  S[Supabase authentication] --> F
  S --> E
```

The processing methods include district masking, raster-window extraction, geodesic area handling, common-valid-pixel comparison, CHIRPS aggregation and latitude-aware averaging, temporal alignment, source fingerprinting, idempotent imports, persistent cache validation, and concurrency control. Correlation does not establish causation.

## Haveri example

The cached December 2022-to-December 2024 Haveri comparison reports approximately 63.68 km² baseline detected water, 65.98 km² comparison detected water, a +2.30 km² difference, and +3.61%. Observation coverage is not prediction accuracy; detected water is not necessarily total surface-water area.

## Technology

React, TypeScript, Vite, Tailwind CSS, Leaflet, Recharts, FastAPI, SQLAlchemy, Alembic, SQLite, Rasterio, NumPy, Pandas, Shapely, PyProj, Xarray/NetCDF4, Supabase, Gemini API, and ReportLab. See dependency manifests for authoritative versions.

## Local setup (Windows PowerShell)

```powershell
# Backend
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
$env:PYTHONPATH='.'
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`. A fresh database contains schema only; acquire/import approved source data and generate overlays as documented in [DATA_SETUP.md](DATA_SETUP.md).

### Environment

Backend: `JALSETU_APP_NAME`, `JALSETU_ENVIRONMENT`, `JALSETU_DATABASE_URL`, `JALSETU_CORS_ORIGINS`, `JALSETU_GEMINI_API_KEY`, `JALSETU_GEMINI_MODEL`, `JALSETU_SUPABASE_URL`, `JALSETU_SUPABASE_ANON_KEY`, `JALSETU_JRC_COMPARISON_CONCURRENCY`.

Frontend: `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`. The frontend key must be a Supabase publishable/anon key, never a service-role secret. Examples intentionally contain no credentials.

## Data sources and limitations

- [JRC Global Surface Water](https://global-surface-water.appspot.com/), v1.5, EC JRC/Google.
- [CHIRPS](https://www.chc.ucsb.edu/data/chirps), v3.0, Climate Hazards Center.
- Karnataka groundwater telemetry and KWRIS catalogue exports; see acquisition/attribution notes in [DATA_SETUP.md](DATA_SETUP.md).
- KGIS-derived district boundaries are used for the pilot geometry.

Data licences and redistribution terms remain those of their providers; raw source datasets are not bundled. JalSetu is a four-district, historical-data pilot. It has no validated groundwater-level trend product, field-verified accuracy assessment, real-time feed, flood forecast, or drought forecast.

## Verification

Run:

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest tests -q
cd ..\frontend; npm run lint; npm run build
```

## Future scope

Potential work includes wider geographic coverage, repeat imports, verified groundwater measurements, individual water-body inventory, longer reference periods, lagged rainfall analysis, more sources, and production deployment/database operations.

## Team

**Auditore Vanguard** — Mohammed Faizan Aliku, Sahil Nalaband, Aditya A.

## License

No repository software licence has been selected. Original source code and third-party datasets are governed separately; review provider terms before reuse.
