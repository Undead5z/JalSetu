import json
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import DatasetSource

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
MANIFEST_DIRECTORY = REPOSITORY_ROOT / "data" / "manifests"
RAW_DIRECTORY = REPOSITORY_ROOT / "data" / "raw"
PROCESSED_DIRECTORY = REPOSITORY_ROOT / "data" / "processed"


def load_manifest(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def register_manifest_source(db: Session, manifest_path: Path) -> DatasetSource:
    manifest = load_manifest(manifest_path)
    source = db.scalar(select(DatasetSource).where(DatasetSource.source_identifier == manifest["source_identifier"]))
    if source is None:
        source = DatasetSource(
            name=manifest["name"], source_identifier=manifest["source_identifier"], provider=manifest["provider"],
            license=manifest.get("license"), version=manifest.get("dataset_version"), access_url=manifest.get("access_url"), source_metadata=manifest,
        )
        db.add(source)
    else:
        source.license = manifest.get("license")
        source.version = manifest.get("dataset_version")
        source.access_url = manifest.get("access_url")
        source.source_metadata = manifest
    db.commit()
    db.refresh(source)
    return source
