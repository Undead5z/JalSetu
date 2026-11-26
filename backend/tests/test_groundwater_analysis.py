from datetime import date
from app.services.groundwater import GroundwaterPoint, depth_trend_direction, seasonal_group, usable_points


def test_units_and_missing_values_are_excluded():
    points = [GroundwaterPoint(date(2024, 4, 1), 5.0, "m_bgl"), GroundwaterPoint(date(2024, 5, 1), None, "m_bgl"), GroundwaterPoint(date(2024, 5, 1), 4.0, "m_amsl")]
    assert usable_points(points, "m_bgl") == [points[0]]


def test_standard_seasonal_groups_are_explicit():
    assert seasonal_group(date(2024, 4, 1)) == "pre_monsoon"
    assert seasonal_group(date(2024, 11, 1)) == "post_monsoon"
    assert seasonal_group(date(2024, 7, 1)) is None


def test_depth_direction_is_descriptive_not_a_benefit_classification():
    deeper = [GroundwaterPoint(date(2020, 4, 1), 4.0, "m_bgl"), GroundwaterPoint(date(2024, 4, 1), 6.0, "m_bgl")]
    shallower = [GroundwaterPoint(date(2020, 4, 1), 6.0, "m_bgl"), GroundwaterPoint(date(2024, 4, 1), 4.0, "m_bgl")]
    assert depth_trend_direction(deeper, "m_bgl") == "deeper"
    assert depth_trend_direction(shallower, "m_bgl") == "shallower"


def test_depth_direction_uses_dates_not_input_order():
    points = [GroundwaterPoint(date(2020, 4, 1), 4.0, "m_bgl"), GroundwaterPoint(date(2024, 4, 1), 6.0, "m_bgl")]
    assert depth_trend_direction(points, "m_bgl") == "deeper"
    assert depth_trend_direction(list(reversed(points)), "m_bgl") == "deeper"
