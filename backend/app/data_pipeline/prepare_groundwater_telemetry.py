import argparse
from pathlib import Path

from app.data_pipeline.groundwater_telemetry import prepare_and_import_stations
from app.db.session import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description="Stream-validate Karnataka telemetry and import only coordinate-validated station metadata.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("../data/processed/groundwater"))
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"input not found: {args.input}")
    with SessionLocal() as db:
        summary = prepare_and_import_stations(db, args.input, args.output)
    print(f"stations_created={summary['stations_created']} stations_updated={summary['stations_updated']} stations_unchanged={summary['stations_unchanged']} raw_observations_imported={summary['raw_observations_imported']} rejected_records={summary['rejected_records']}")


if __name__ == "__main__":
    main()
