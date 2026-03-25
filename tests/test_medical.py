import httpx
import pytest
from unittest.mock import AsyncMock, patch

from src.medical.models.schemas import MedicalAnalyzeResponse

CLINICAL_TEXT = "Paciente masculino, 45 anos, com febre alta e tosse seca há 3 dias."

_EXPECTED = MedicalAnalyzeResponse(
    clinical_summary="Paciente com febre e tosse produtiva.",
    diagnoses=["Pneumonia bacteriana", "Gripe"],
    treatments=["Amoxicilina 500mg 8/8h por 7 dias", "Repouso"],
)


def test_analyze_success(client):
    """POST /medical/analyze → 200 com estrutura correta."""
    with patch(
        "src.medical.medical_services.MedicalService.analyze_text",
        new_callable=AsyncMock,
        return_value=_EXPECTED,
    ):
        response = client.post("/medical/analyze", json={"text": CLINICAL_TEXT})

    assert response.status_code == 200
    body = response.json()
    assert body["clinical_summary"] == _EXPECTED.clinical_summary
    assert body["diagnoses"] == _EXPECTED.diagnoses
    assert body["treatments"] == _EXPECTED.treatments


def test_analyze_rejects_text_shorter_than_10_chars(client):
    """Texto com menos de 10 caracteres deve retornar 422."""
    response = client.post("/medical/analyze", json={"text": "curto"})
    assert response.status_code == 422


def test_analyze_missing_text_field_returns_422(client):
    """Requisição sem o campo 'text' deve retornar 422."""
    response = client.post("/medical/analyze", json={})
    assert response.status_code == 422


def test_analyze_rate_limit_returns_429(client):
    """RateLimitError do OpenAI deve mapear para HTTP 429."""
    from openai import RateLimitError

    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    resp = httpx.Response(429, request=req)
    error = RateLimitError("quota exceeded", response=resp, body=None)

    with patch(
        "src.medical.medical_services.MedicalService.analyze_text",
        new_callable=AsyncMock,
        side_effect=error,
    ):
        response = client.post("/medical/analyze", json={"text": CLINICAL_TEXT})

    assert response.status_code == 429


def test_analyze_auth_error_returns_502(client):
    """AuthenticationError do OpenAI deve mapear para HTTP 502."""
    from openai import AuthenticationError

    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    resp = httpx.Response(401, request=req)
    error = AuthenticationError("invalid api key", response=resp, body=None)

    with patch(
        "src.medical.medical_services.MedicalService.analyze_text",
        new_callable=AsyncMock,
        side_effect=error,
    ):
        response = client.post("/medical/analyze", json={"text": CLINICAL_TEXT})

    assert response.status_code == 502


def test_analyze_generic_error_returns_500(client):
    """Erros inesperados devem retornar HTTP 500."""
    with patch(
        "src.medical.medical_services.MedicalService.analyze_text",
        new_callable=AsyncMock,
        side_effect=RuntimeError("unexpected LLM error"),
    ):
        response = client.post("/medical/analyze", json={"text": CLINICAL_TEXT})

    assert response.status_code == 500
