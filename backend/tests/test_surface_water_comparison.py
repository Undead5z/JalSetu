import math
from app.services.surface_water import compare_area_hectares


def test_area_change_and_percentage_are_deterministic():
    result = compare_area_hectares(10.0, 12.5)
    assert result.absolute_change_ha == 2.5
    assert result.percentage_change == 25.0
    assert result.warning is None


def test_zero_reference_has_no_percentage():
    result = compare_area_hectares(0.0, 3.0)
    assert result.absolute_change_ha == 3.0
    assert result.percentage_change is None
    assert result.warning is not None


def test_missing_or_non_finite_area_is_not_compared():
    assert compare_area_hectares(None, 4.0).absolute_change_ha is None
    assert compare_area_hectares(math.nan, 4.0).percentage_change is None
