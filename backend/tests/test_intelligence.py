from datetime import date
from app.services.intelligence import Signal, align_by_month, assessment_payload, investigation_flags


def signal(source, when, value, identifier):
    scope = {"surface_water": "water_body", "groundwater": "monitoring_station", "rainfall": "region"}[source]
    unit = {"surface_water": "ha", "groundwater": "m_bgl", "rainfall": "mm"}[source]
    return Signal(source, when, value, unit, scope, identifier, True)


def test_alignment_requires_at_least_two_sources_in_same_month():
    aligned = align_by_month([signal("rainfall", date(2024, 6, 1), 1, 1), signal("surface_water", date(2024, 6, 2), 2, 2), signal("groundwater", date(2024, 7, 1), 3, 3)])
    assert list(aligned) == ["2024-06"]


def test_missing_data_does_not_create_contradiction():
    assert investigation_flags([], [signal("groundwater", date(2024, 1, 1), 2, 1)], []) == []


def test_contrasting_trends_become_investigation_flags_with_evidence():
    surface = [signal("surface_water", date(2020, 1, 1), 10, 1), signal("surface_water", date(2024, 1, 1), 8, 2)]
    groundwater = [signal("groundwater", date(2020, 1, 1), 3, 3), signal("groundwater", date(2024, 1, 1), 5, 4)]
    rainfall = [signal("rainfall", date(2020, 1, 1), 20, 5), signal("rainfall", date(2024, 1, 1), 25, 6)]
    finding = investigation_flags(surface, groundwater, rainfall)[0]
    assert finding.evidence_ids
    assert "No causal relationship" in finding.limitations[1]


def test_assessment_exposes_missing_provenance():
    item = signal("rainfall", date(2024, 1, 1), 20, 1)
    payload = assessment_payload([item.__class__(**{**item.__dict__, "provenance_present": False})])
    assert payload["quality_flags"][0]["code"] == "missing_provenance"
