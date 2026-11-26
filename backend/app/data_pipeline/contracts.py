from datetime import date, datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class Provenance(BaseModel):
    source_url: HttpUrl
    citation: str = Field(min_length=3)
    original_file: str = Field(min_length=1)
    retrieved_at: datetime
    imported_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ObservationRecord(BaseModel):
    observation_date: date
    period_start: date | None = None
    period_end: date | None = None
    latitude: float | None = None
    longitude: float | None = None
    measurement_type: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)
    method: str = Field(min_length=1)
    source_record_identifier: str | None = None
    dataset_version: str | None = None
    quality_metadata: dict[str, Any] = Field(default_factory=dict)
    provenance: Provenance
    is_estimated: bool = False

    @field_validator("latitude")
    @classmethod
    def valid_latitude(cls, value: float | None) -> float | None:
        if value is not None and not -90 <= value <= 90:
            raise ValueError("latitude must be in [-90, 90]")
        return value

    @field_validator("longitude")
    @classmethod
    def valid_longitude(cls, value: float | None) -> float | None:
        if value is not None and not -180 <= value <= 180:
            raise ValueError("longitude must be in [-180, 180]")
        return value

    @model_validator(mode="after")
    def valid_period(self) -> "ObservationRecord":
        if self.period_start and self.period_end and self.period_end < self.period_start:
            raise ValueError("period_end cannot precede period_start")
        return self


class SurfaceWaterRecord(ObservationRecord):
    record_type: Literal["surface_water"] = "surface_water"

    @field_validator("unit")
    @classmethod
    def valid_surface_unit(cls, value: str) -> str:
        if value not in {"percent", "km2", "ha", "class"}:
            raise ValueError("surface-water unit must be percent, km2, ha, or class")
        return value


class GroundwaterRecord(ObservationRecord):
    record_type: Literal["groundwater"] = "groundwater"
    station_code: str = Field(min_length=1)

    @field_validator("unit")
    @classmethod
    def valid_groundwater_unit(cls, value: str) -> str:
        if value not in {"m_bgl", "m_amsl"}:
            raise ValueError("groundwater unit must be m_bgl or m_amsl")
        return value

    @model_validator(mode="after")
    def station_coordinates_required(self) -> "GroundwaterRecord":
        if self.latitude is None or self.longitude is None:
            raise ValueError("groundwater records require station coordinates")
        return self


class RainfallRecord(ObservationRecord):
    record_type: Literal["rainfall"] = "rainfall"

    @field_validator("unit")
    @classmethod
    def valid_rainfall_unit(cls, value: str) -> str:
        if value != "mm":
            raise ValueError("rainfall unit must be mm")
        return value


def duplicate_key(source_id: int, record: ObservationRecord) -> tuple[object, ...]:
    return (source_id, record.source_record_identifier, record.observation_date, record.measurement_type, record.value, record.unit)
