"""Run only after source access, licence, coverage and pilot compatibility have been approved."""
import argparse
import shutil
from pathlib import Path
from app.data_pipeline.adapters import CgwbGroundwaterCsvAdapter, ChirpsRainfallCsvAdapter, JrcSurfaceWaterCsvAdapter
from app.data_pipeline.ingest import import_records
from app.data_pipeline.manifests import MANIFEST_DIRECTORY, RAW_DIRECTORY, register_manifest_source
from app.db.session import SessionLocal

ADAPTERS = {"surface-water": JrcSurfaceWaterCsvAdapter(), "groundwater": CgwbGroundwaterCsvAdapter(), "rainfall": ChirpsRainfallCsvAdapter()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Import an approved, provenance-complete JalSetu source export.")
    parser.add_argument("kind", choices=ADAPTERS)
    parser.add_argument("manifest", help="Manifest filename under data/manifests")
    parser.add_argument("input", type=Path, help="Approved CSV export; copied into data/raw before parsing")
    args = parser.parse_args()
    manifest_path = MANIFEST_DIRECTORY / args.manifest
    if not manifest_path.exists():
        parser.error(f"manifest not found: {manifest_path}")
    if not args.input.is_file():
        parser.error(f"input not found: {args.input}")
    RAW_DIRECTORY.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIRECTORY / args.input.name
    shutil.copy2(args.input, raw_path)
    records = ADAPTERS[args.kind].parse(raw_path)
    with SessionLocal() as db:
        source = register_manifest_source(db, manifest_path)
        job = import_records(db, source, records, manifest_path)
    print(f"imported {job.records_imported} {args.kind} records; job={job.id}")


if __name__ == "__main__":
    main()
