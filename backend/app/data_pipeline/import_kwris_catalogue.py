import argparse
from pathlib import Path
from app.data_pipeline.kwris_catalogue import import_kwris_catalogue
from app.db.session import SessionLocal

parser = argparse.ArgumentParser(description="Import validated KWRIS station-directory entries.")
parser.add_argument("input", type=Path)
args = parser.parse_args()
if not args.input.is_file(): parser.error(f"input not found: {args.input}")
with SessionLocal() as db: print(import_kwris_catalogue(db, args.input))
