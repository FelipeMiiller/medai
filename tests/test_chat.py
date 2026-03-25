import pytest
from unittest.mock import AsyncMock, patch

from src.chat.models.schemas import ChatMessage

_PRONTUARIO = "Paciente com histórico de hipertensão e diabetes tipo 2."

VALID_REQUEST = {
    "input_inicial": _PRONTUARIO,
    "user_message": "Qual é o diagnóstico mais provável?",
    "history": [],
}

_MOCK_HISTORY = [
    ChatMessage(role="user", content="Qual é o diagnóstico?"),
    ChatMessage(role="assistant", content="Provável hipertensão."),
]


def test_chat_message_success(client):
    """POST /chat/message/ → 200 com response e history."""
    with patch(
        "src.chat.chat_services.ChatService.get_chat_response",
        new_callable=AsyncMock,
        return_value=("Provável hipertensão.", _MOCK_HISTORY),
    ):
        response = client.post("/chat/message/", json=VALID_REQUEST)

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "Provável hipertensão."
    assert isinstance(body["history"], list)
    assert len(body["history"]) == 2


def test_chat_message_empty_input_inicial_returns_400(client):
    """input_inicial vazio deve retornar 400 (BusinessLogicError)."""
    payload = {**VALID_REQUEST, "input_inicial": ""}
    response = client.post("/chat/message/", json=payload)
    assert response.status_code == 400


def test_chat_message_whitespace_input_inicial_returns_400(client):
    """input_inicial com apenas espaços deve retornar 400."""
    payload = {**VALID_REQUEST, "input_inicial": "   "}
    response = client.post("/chat/message/", json=payload)
    assert response.status_code == 400


def test_chat_message_missing_input_inicial_returns_422(client):
    """Campo obrigatório input_inicial ausente deve retornar 422 (pydantic)."""
    payload = {"user_message": "Pergunta", "history": []}
    response = client.post("/chat/message/", json=payload)
    assert response.status_code == 422


def test_chat_message_history_defaults_to_empty_list(client):
    """history é opcional — omiti-lo não deve causar erro."""
    payload = {"input_inicial": _PRONTUARIO, "user_message": "Pergunta?"}
    with patch(
        "src.chat.chat_services.ChatService.get_chat_response",
        new_callable=AsyncMock,
        return_value=("Resposta.", []),
    ):
        response = client.post("/chat/message/", json=payload)

    assert response.status_code == 200


def test_chat_message_server_error_returns_500(client):
    """Erros inesperados no service devem retornar 500."""
    with patch(
        "src.chat.chat_services.ChatService.get_chat_response",
        new_callable=AsyncMock,
        side_effect=RuntimeError("unexpected"),
    ):
        response = client.post("/chat/message/", json=VALID_REQUEST)

    assert response.status_code == 500
