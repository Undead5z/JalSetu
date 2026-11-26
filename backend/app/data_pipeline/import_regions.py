import argparse
from pathlib import Path

from app.data_pipeline.regions import import_karnataka_district_boundaries
from app.db.session import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and import reviewed Karnataka district boundaries.")
    parser.add_argument("input", type=Path, help="User-supplied KGIS GeoJSON boundary file")
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"input not found: {args.input}")
    with SessionLocal() as db:
        result = import_karnataka_district_boundaries(db, args.input)
    print(f"created={result.created} updated={result.updated} unchanged={result.unchanged} source_id={result.source_id}")


if __name__ == "__main__":
    main()
