import httpx
from app.services.gemini_assessment import AssessmentRequest, EvidenceReference, GeminiAssessmentService, ValidatedFinding


def request():
    return AssessmentRequest(findings=[ValidatedFinding(code="contrast", title="Indicators move in different directions", evidence_ids=["rainfall:1"])], evidence=[EvidenceReference(evidence_id="rainfall:1", source_identifier="dataset-1", observation_date="2024-01-01", value=12.0, unit="mm")], quality_limitations=["Spatial scale differs."])


def client_with(payload, status=200):
    return httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(status, json=payload)))


def test_missing_key_uses_deterministic_fallback():
    result = GeminiAssessmentService(api_key=None).explain(request())
    assert result.mode == "deterministic_fallback"
    assert result.evidence_references == ["rainfall:1"]


def test_malformed_gemini_response_falls_back():
    result = GeminiAssessmentService("key", client_with({"candidates": []})).explain(request())
    assert result.mode == "deterministic_fallback"


def test_unsupported_citation_is_rejected_to_fallback():
    answer = {"candidates": [{"content": {"parts": [{"text": '{"executive_summary":"Valid","key_observations":[],"contrasting_trends":[],"possible_explanations_requiring_investigation":[],"data_limitations":[],"suggested_follow_up_actions":[],"evidence_references":["rainfall:999"]}'}]}}]}
    assert GeminiAssessmentService("key", client_with(answer)).explain(request()).mode == "deterministic_fallback"


def test_network_failure_falls_back():
    transport = httpx.MockTransport(lambda _: (_ for _ in ()).throw(httpx.ConnectError("offline")))
    assert GeminiAssessmentService("key", httpx.Client(transport=transport)).explain(request()).mode == "deterministic_fallback"
