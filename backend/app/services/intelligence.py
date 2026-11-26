from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal

SourceKind = Literal["surface_water", "groundwater", "rainfall"]


@dataclass(frozen=True)
class Signal:
    source: SourceKind
    observation_date: date
    value: float
    unit: str
    spatial_scope: Literal["water_body", "monitoring_station", "region"]
    observation_id: int
    provenance_present: bool


@dataclass(frozen=True)
class Finding:
    code: str
    title: str
    evidence_ids: list[int]
    limitations: list[str]


def align_by_month(signals: list[Signal]) -> dict[str, list[Signal]]:
    aligned: dict[str, list[Signal]] = {}
    for signal in signals:
        aligned.setdefault(signal.observation_date.strftime("%Y-%m"), []).append(signal)
    return {period: values for period, values in aligned.items() if len({value.source for value in values}) >= 2}


def direction(values: list[Signal]) -> str | None:
    if len(values) < 2:
        return None
    ordered = sorted(values, key=lambda item: item.observation_date)
    delta = ordered[-1].value - ordered[0].value
    return "up" if delta > 0 else "down" if delta < 0 else "flat"


def investigation_flags(surface: list[Signal], groundwater: list[Signal], rainfall: list[Signal]) -> list[Finding]:
    flags: list[Finding] = []
    surface_direction, groundwater_direction, rainfall_direction = direction(surface), direction(groundwater), direction(rainfall)
    base_limits = ["Investigation flag only; observations have different spatial supports.", "No causal relationship is established."]
    if rainfall_direction == "up" and groundwater_direction == "up":
        flags.append(Finding("rainfall_deeper_groundwater", "Increasing rainfall and deeper groundwater measurements", [item.observation_id for item in rainfall + groundwater], base_limits))
    if rainfall_direction == "up" and surface_direction == "down":
        flags.append(Finding("rainfall_declining_surface", "Increasing rainfall and declining surface-water area", [item.observation_id for item in rainfall + surface], base_limits))
    if surface_direction and groundwater_direction and surface_direction != groundwater_direction:
        flags.append(Finding("surface_groundwater_contrast", "Surface-water and groundwater indicators move in different directions", [item.observation_id for item in surface + groundwater], base_limits))
    return flags


def assessment_payload(signals: list[Signal]) -> dict:
    missing_provenance = [signal.observation_id for signal in signals if not signal.provenance_present]
    groups = {source: [signal for signal in signals if signal.source == source] for source in ("surface_water", "groundwater", "rainfall")}
    flags = investigation_flags(groups["surface_water"], groups["groundwater"], groups["rainfall"])
    return {"findings": [asdict(flag) for flag in flags], "alignment_periods": list(align_by_month(signals)), "quality_flags": ([{"code": "missing_provenance", "observation_ids": missing_provenance}] if missing_provenance else []), "spatial_scope_note": "Water-body, monitoring-station, and region observations remain distinct spatial supports."}
