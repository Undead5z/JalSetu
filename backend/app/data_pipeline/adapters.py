import csv
import json
from pathlib import Path
from typing import Generic, TypeVar
from pydantic import BaseModel
from app.data_pipeline.contracts import GroundwaterRecord, RainfallRecord, SurfaceWaterRecord

T = TypeVar("T", bound=BaseModel)


class ImportFormatError(ValueError):
    pass


class CsvAdapter(Generic[T]):
    record_model: type[T]
    required_columns: set[str]

    def parse(self, path: Path) -> list[T]:
        if not path.exists() or not path.is_file():
            raise ImportFormatError(f"raw source file does not exist: {path}")
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            columns = set(reader.fieldnames or [])
            missing = self.required_columns - columns
            if missing:
                raise ImportFormatError(f"missing required columns: {', '.join(sorted(missing))}")
            records: list[T] = []
            for line_number, row in enumerate(reader, start=2):
                try:
                    records.append(self.record_model.model_validate(self._normalize(row)))
                except Exception as exc:
                    raise ImportFormatError(f"invalid row {line_number}: {exc}") from exc
        return records

    @staticmethod
    def _normalize(row: dict[str, str | None]) -> dict[str, object]:
        numeric = {"value", "latitude", "longitude"}
        data: dict[str, object] = {key: value for key, value in row.items() if value not in (None, "")}
        for key in numeric & data.keys():
            data[key] = float(str(data[key]))
        for key in {"provenance", "quality_metadata"} & data.keys():
            try:
                data[key] = json.loads(str(data[key]))
            except json.JSONDecodeError as exc:
                raise ImportFormatError(f"{key} must be valid JSON") from exc
        return data


class JrcSurfaceWaterCsvAdapter(CsvAdapter[SurfaceWaterRecord]):
    """Imports a user-produced JRC zonal/statistical export; it does not invent satellite processing."""
    record_model = SurfaceWaterRecord
    required_columns = {"observation_date", "measurement_type", "value", "unit", "method", "provenance"}


class CgwbGroundwaterCsvAdapter(CsvAdapter[GroundwaterRecord]):
    """Imports an approved CGWB/NWIC machine-readable export with datum-preserving units."""
    record_model = GroundwaterRecord
    required_columns = {"station_code", "latitude", "longitude", "observation_date", "measurement_type", "value", "unit", "method", "provenance"}


class ChirpsRainfallCsvAdapter(CsvAdapter[RainfallRecord]):
    """Imports a documented CHIRPS zonal extraction; grid aggregation method belongs in provenance/method."""
    record_model = RainfallRecord
    required_columns = {"observation_date", "measurement_type", "value", "unit", "method", "provenance"}
