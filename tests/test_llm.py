import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch

from src.common.utils.llm import (
    LLMService,
    _build_input,
    _extract_text,
    _handle_http_error,
    _get_api_key,
)
from src.core.errors import RateLimitError, ServiceUnavailableError


# ── _build_input ──────────────────────────────────────────────────────────────


class TestBuildInput:
    def test_plain_string_without_params(self):
        assert _build_input("Hello world", {}) == "Hello world"

    def test_string_template_with_params(self):
        assert _build_input("Hello {name}", {"name": "Alice"}) == "Hello Alice"

    def test_list_messages_passthrough(self):
        messages = [{"role": "user", "content": "Olá"}]
        assert _build_input(messages, {}) == [{"role": "user", "content": "Olá"}]

    def test_empty_list_returns_fallback_string(self):
        assert _build_input([], {}) == "Olá"

    def test_list_message_missing_role_defaults_to_user(self):
        result = _build_input([{"content": "teste"}], {})
        assert result[0]["role"] == "user"


# ── _extract_text ─────────────────────────────────────────────────────────────


class TestExtractText:
    def test_extracts_content_from_valid_response(self):
        body = {"choices": [{"message": {"content": "resposta"}}]}
        assert _extract_text(body) == "resposta"

    def test_raises_runtime_error_on_missing_choices_key(self):
        with pytest.raises(RuntimeError):
            _extract_text({})

    def test_raises_runtime_error_on_empty_choices_list(self):
        with pytest.raises(RuntimeError):
            _extract_text({"choices": []})


# ── _handle_http_error ────────────────────────────────────────────────────────


class TestHandleHttpError:
    def _make_error(self, status_code: int) -> httpx.HTTPStatusError:
        req = httpx.Request("POST", "https://example.com")
        resp = httpx.Response(status_code, request=req)
        return httpx.HTTPStatusError("err", request=req, response=resp)

    def test_429_raises_rate_limit_error(self):
        with pytest.raises(RateLimitError):
            _handle_http_error(self._make_error(429))

    def test_502_raises_service_unavailable(self):
        with pytest.raises(ServiceUnavailableError):
            _handle_http_error(self._make_error(502))

    def test_503_raises_service_unavailable(self):
        with pytest.raises(ServiceUnavailableError):
            _handle_http_error(self._make_error(503))

    def test_504_raises_service_unavailable(self):
        with pytest.raises(ServiceUnavailableError):
            _handle_http_error(self._make_error(504))

    def test_other_status_raises_runtime_error(self):
        with pytest.raises(RuntimeError):
            _handle_http_error(self._make_error(400))


# ── _get_api_key ──────────────────────────────────────────────────────────────


def test_get_api_key_raises_when_llm_key_is_none():
    with patch("src.common.utils.llm.get_settings") as mock:
        mock.return_value.llm_key = None
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            _get_api_key()


# ── LLMService ────────────────────────────────────────────────────────────────


class TestLLMServiceGetResponse:
    async def test_returns_text_on_success(self):
        fake_body = {"choices": [{"message": {"content": "Olá!"}}]}
        mock_resp = MagicMock()
        mock_resp.json.return_value = fake_body
        mock_resp.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_resp)

        with (
            patch("src.common.utils.llm._get_api_key", return_value="fake-key"),
            patch("src.common.utils.llm._make_client", return_value=mock_client),
        ):
            svc = LLMService()
            result = await svc.get_response("Olá", stream=False)

        assert result == "Olá!"

    async def test_propagates_rate_limit_error(self):
        req = httpx.Request("POST", "https://example.com")
        resp = httpx.Response(429, request=req)
        http_error = httpx.HTTPStatusError("error", request=req, response=resp)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(side_effect=http_error)

        with (
            patch("src.common.utils.llm._get_api_key", return_value="fake-key"),
            patch("src.common.utils.llm._make_client", return_value=mock_client),
        ):
            svc = LLMService()
            with pytest.raises(RateLimitError):
                await svc.get_response("Olá")

    async def test_propagates_connect_error_as_runtime_error(self):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(
            side_effect=httpx.ConnectError("connection refused")
        )

        with (
            patch("src.common.utils.llm._get_api_key", return_value="fake-key"),
            patch("src.common.utils.llm._make_client", return_value=mock_client),
        ):
            svc = LLMService()
            with pytest.raises(RuntimeError, match="conectar"):
                await svc.get_response("Olá")
