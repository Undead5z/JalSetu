# Architecture

## Application boundaries

- `frontend/`: React/Vite user interface, Leaflet maps, Recharts views, Supabase browser session handling, and public report-download requests.
- `backend/`: FastAPI routes, SQLAlchemy models, Alembic migrations, authorization, evidence validation, Gemini gateway, and ReportLab PDFs.
- `backend/app/data_pipeline/`: ingestion, geometry/raster processing, JRC overlays, and comparison support.
- `data/`: local raw inputs and generated assets; large scientific files and caches are not versioned.

## Data flow

Raw source files are ingested through source-specific validation into SQLite with provenance, dataset version, source identifier, dates, units, quality metadata, and import records. Raster workflows mask district geometry, calculate compatible detected-water measures, write display overlays, and cache common-valid-pixel comparisons keyed by source fingerprints and geometry identity.

Rainfall and surface-water analytics use compatible monthly units, finite values, temporal alignment, explicit duplicate exclusion, coverage screening, same-calendar-month references, and Pearson correlation only when minimum sample and variance requirements hold.

## Evidence and report flow

The backend validates requested evidence against stored observations before Gemini assessment or report generation. Report context is recomputed from stored records. Gemini receives validated evidence only and has a deterministic fallback. PDF generation uses stored context, generated assets when present, and clear availability notes when optional assets are absent.

## Authentication and authorization

Supabase verifies browser sessions. The FastAPI backend verifies bearer tokens with Supabase, then resolves local profiles using immutable `auth_subject`, never user-controlled role metadata. Roles are stored server-side. Saved-report list/delete operations are owner-scoped; administrative endpoints require the server-side administrator role. The administrator provisioning script only promotes an already bound explicit subject.

## Operational notes

JRC comparison work is concurrency-controlled and cached. Generated overlays/cache products, local SQLite databases, virtual environments, and downloaded source data are ignored for Git. See `DATA_SETUP.md` for acquisition and regeneration steps.
