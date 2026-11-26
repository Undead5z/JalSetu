import pytest
from pydantic import ValidationError
from app.services.gemini_assessment import EvidenceReference, ValidatedFinding
from app.services.reporting import EvidenceReportRequest, generate_evidence_report


def request(**changes):
    data = {"title": "Karnataka water assessment", "region_name": "Pilot region", "geographic_scope": "Water bodies, wells, and region rainfall", "analysis_period": "2020–2024", "findings": [ValidatedFinding(code="contrast", title="Indicators move in different directions", evidence_ids=["rainfall:1"])], "evidence": [EvidenceReference(evidence_id="rainfall:1", source_identifier="rain-source", observation_date="2024-01-01", value=12, unit="mm")], "quality_limitations": ["Spatial supports differ."]}
    data.update(changes)
    return EvidenceReportRequest(**data)


def test_complete_report_is_a_valid_pdf():
    pdf, report_id = generate_evidence_report(request())
    assert pdf.startswith(b"%PDF")
    assert report_id.startswith("JS-")


def test_partial_report_without_ai_is_valid():
    pdf, _ = generate_evidence_report(request(quality_limitations=[]))
    assert len(pdf) > 1000


def test_missing_evidence_is_rejected():
    with pytest.raises(ValidationError):
        EvidenceReportRequest(title="Missing evidence", region_name="Region", geographic_scope="Scope", analysis_period="2024", findings=[ValidatedFinding(code="x", title="x", evidence_ids=["x:1"])], evidence=[])
