from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from math import isfinite

PRE_MONSOON_MONTHS = frozenset({4, 5})
POST_MONSOON_MONTHS = frozenset({10, 11})


@dataclass(frozen=True)
class GroundwaterPoint:
    observation_date: date
    value: float | None
    unit: str


def seasonal_group(observation_date: date) -> str | None:
    if observation_date.month in PRE_MONSOON_MONTHS:
        return "pre_monsoon"
    if observation_date.month in POST_MONSOON_MONTHS:
        return "post_monsoon"
    return None


def usable_points(points: Iterable[GroundwaterPoint], unit: str) -> list[GroundwaterPoint]:
    return [point for point in points if point.unit == unit and point.value is not None and isfinite(point.value)]


def depth_trend_direction(points: Iterable[GroundwaterPoint], unit: str) -> str | None:
    """Returns descriptive direction only; it intentionally does not classify environmental benefit or harm."""
    valid = sorted(usable_points(points, unit), key=lambda point: point.observation_date)
    if len(valid) < 2:
        return None
    delta = valid[-1].value - valid[0].value
    if delta > 0:
        return "deeper"
    if delta < 0:
        return "shallower"
    return "no_change"
