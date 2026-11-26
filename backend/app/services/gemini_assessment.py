"""Guarded Gemini explanations for already validated environmental evidence."""
import json
import logging
import re
from typing import Any

import httpx
from pydantic import BaseModel, Field, field_validator
from app.core.config import get_settings

logger = logging.getLogger(__name__)
_UNSET = object()


class EvidenceReference(BaseModel):
    evidence_id: str
    source_identifier: str
    observation_date: str
    value: float | None = None
    unit: str | None = None
    limitation: str | None = None


class ValidatedFinding(BaseModel):
    code: str
    title: str
    evidence_ids: list[str] = Field(min_length=1)
    limitations: list[str] = Field(default_factory=list)


class AssessmentRequest(BaseModel):
    findings: list[ValidatedFinding] = Field(min_length=1)
    evidence: list[EvidenceReference] = Field(min_length=1)
    quality_limitations: list[str] = Field(default_factory=list)

    @field_validator("findings")
    @classmethod
    def no_duplicate_codes(cls, findings: list[ValidatedFinding]):
        if len({item.code for item in findings}) != len(findings):
            raise ValueError("Finding codes must be unique")
        return findings


class AssessmentResponse(BaseModel):
    mode: str
    executive_summary: str
    key_observations: list[str]
    contrasting_trends: list[str]
    possible_explanations_requiring_investigation: list[str]
    data_limitations: list[str]
    suggested_follow_up_actions: list[str]
    evidence_references: list[str]


def _fallback(request: AssessmentRequest) -> AssessmentResponse:
    titles = "; ".join(item.title for item in request.findings)
    refs = [item.evidence_id for item in request.evidence]
    return AssessmentResponse(
        mode="deterministic_fallback",
        executive_summary=f"Validated comparison findings: {titles}. These patterns are investigation flags, not causal conclusions.",
        key_observations=[item.title for item in request.findings],
        contrasting_trends=[item.title for item in request.findings if "different directions" in item.title.lower()],
        possible_explanations_requiring_investigation=["Review local hydrology, abstraction, observation timing, and land-use context using additional verified evidence."],
        data_limitations=request.quality_limitations or ["Interpret streams according to their distinct spatial and temporal coverage."],
        suggested_follow_up_actions=["Review the cited observations and collect compatible repeat measurements before drawing conclusions."],
        evidence_references=refs,
    )


def _validate_response(payload: dict[str, Any], request: AssessmentRequest) -> AssessmentResponse:
    result = AssessmentResponse.model_validate({**payload, "mode": "gemini"})
    allowed = {item.evidence_id for item in request.evidence}
    if not set(result.evidence_references).issubset(allowed):
        raise ValueError("Gemini response cites unsupported evidence")
    # Guard against unsupported numerical claims in free-text sections.
    allowed_numbers = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(request.model_dump())))
    prose = " ".join([result.executive_summary, *result.key_observations, *result.contrasting_trends, *result.possible_explanations_requiring_investigation])
    if any(number not in allowed_numbers for number in re.findall(r"\d+(?:\.\d+)?", prose)):
        raise ValueError("Gemini response contains unsupported numerical claim")
    return result


class GeminiAssessmentService:
    def __init__(self, api_key: str | None | object = _UNSET, model: str | None = None, client: httpx.Client | None = None):
        settings = get_settings()
        self.api_key = settings.gemini_api_key if api_key is _UNSET else api_key
        self.model = model or settings.gemini_model
        self.client = client or httpx.Client(timeout=20)

    def _available_model(self) -> str | None:
        """Return the configured generateContent model, never silently substitute one."""
        try:
            response = self.client.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": self.api_key})
            response.raise_for_status()
            models = response.json().get("models", [])
            supported = [item.get("name", "").removeprefix("models/") for item in models if "generateContent" in item.get("supportedGenerationMethods", [])]
            if self.model in supported:
                return self.model
            logger.warning("Configured Gemini model is unavailable for generateContent; supported models: %s", ", ".join(supported) or "none")
        except (httpx.HTTPError, ValueError, KeyError) as error:
            logger.warning("Gemini model discovery failed (%s); using deterministic fallback", type(error).__name__)
        return None

    def explain(self, request: AssessmentRequest) -> AssessmentResponse:
        if not self.api_key:
            logger.info("Gemini API key is not configured; using deterministic fallback")
            return _fallback(request)
        model = self._available_model()
        if not model:
            return _fallback(request)
        prompt = """Return JSON only with executive_summary, key_observations, contrasting_trends, possible_explanations_requiring_investigation, data_limitations, suggested_follow_up_actions, evidence_references. Use ONLY this validated payload. Do not invent measurements, confidence, sources, causation, or diagnoses. Phrase explanations as requiring investigation. Every cited evidence ID must be from evidence.\n""" + json.dumps(request.model_dump())
        try:
            response = self.client.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", params={"key": self.api_key}, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}})
            response.raise_for_status()
            text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return _validate_response(json.loads(text), request)
        except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError, ValueError) as error:
            logger.warning("Gemini generation failed for model %s (%s); using deterministic fallback", model, type(error).__name__)
            return _fallback(request)
