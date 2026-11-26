import argparse
from pathlib import Path

from app.data_pipeline.groundwater_telemetry import stage_raw_telemetry
from app.db.session import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage raw Karnataka telemetry without assigning a groundwater datum.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--batch-size", type=int, default=1000)
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"input not found: {args.input}")
    with SessionLocal() as db:
        result = stage_raw_telemetry(db, args.input, args.batch_size)
    print(result)


if __name__ == "__main__":
    main()
