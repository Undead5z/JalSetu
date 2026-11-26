from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class AreaComparison:
    reference_area_ha: float | None
    newer_area_ha: float | None
    absolute_change_ha: float | None
    percentage_change: float | None
    warning: str | None


def compare_area_hectares(reference_area_ha: float | None, newer_area_ha: float | None) -> AreaComparison:
    """Deterministic calculation only; it does not infer cause or environmental significance."""
    values = (reference_area_ha, newer_area_ha)
    if any(value is None or not isfinite(value) for value in values):
        return AreaComparison(reference_area_ha, newer_area_ha, None, None, "Area comparison requires two finite hectare observations.")
    absolute_change = newer_area_ha - reference_area_ha
    if reference_area_ha == 0:
        return AreaComparison(reference_area_ha, newer_area_ha, absolute_change, None, "Percentage change is undefined when the reference area is zero.")
    return AreaComparison(reference_area_ha, newer_area_ha, absolute_change, absolute_change / reference_area_ha * 100, None)
