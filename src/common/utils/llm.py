"""
LLM Service — OpenAI Responses API

Comunicação direta com https://api.openai.com/v1/responses via httpx.
Mantém a mesma interface pública do LLMService anterior.
"""

import json
import logging
from typing import Annotated, AsyncIterator, Literal, Optional, Union, overload

import httpx
from fastapi import Depends

from src.common.config.load_config import get_settings
from src.core.errors import RateLimitError, ServiceUnavailableError

logger = logging.getLogger(__name__)

# ── Input conversion ───────────────────────────────────────────────────────────


def _build_input(
    instructions: Union[str, list],
    template_parameters: dict,
) -> Union[str, list]:
    """
    Converts prompt instructions to the Responses API `input` field.

    - str  → applies .format(**params), returns string
    - list → list of {role, content} dicts
    """
    if isinstance(instructions, str):
        return (
            instructions.format(**template_parameters)
            if template_parameters
            else instructions
        )

    return [
        {"role": msg.get("role", "user"), "content": str(msg.get("content", ""))}
        for msg in instructions
    ] or "Olá"


def _extract_text(body: dict) -> str:
    """Extracts text from a Chat Completions response body."""
    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Unexpected Chat Completions format: {body}") from exc


def _handle_http_error(e: httpx.HTTPStatusError) -> None:
    code = e.response.status_code
    if code == 429:
        raise RateLimitError(
            detail={
                "message": "Limite de Taxa Excedido",
                "description": "OpenAI está limitando requisições. Aguarde e tente novamente.",
            }
        ) from e
    if code in (502, 503, 504):
        raise ServiceUnavailableError(
            detail={
                "message": "IA Temporariamente Indisponível",
                "description": f"OpenAI indisponível (HTTP {code}). Tente novamente em instantes.",
            }
        ) from e
    raise RuntimeError(
        f"Erro OpenAI Responses API (HTTP {code}): {e.response.text}"
    ) from e


def _make_client(timeout_read: float = 120.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(connect=30.0, read=timeout_read, write=30.0, pool=10.0),
        verify=False,  # Ambiente com proxy corporativo / cert auto-assinado
    )


def _get_api_key() -> str:
    """Returns the LLM API key from settings (works for both OpenAI and Groq)."""
    key = get_settings().llm_key
    if not key:
        raise RuntimeError("OPENAI_API_KEY não configurada no ambiente.")
    return key


# ==================================================
# 🤖 LLMService
# ==================================================


class LLMService:
    """
    Service responsável pela comunicação com a OpenAI Responses API.

    Interface pública:
      - get_response(instructions, template_parameters, llm_temperature, stream)
      - list_models()
    """

    def __init__(self) -> None:
        self._model = get_settings().llm_model
        self._base_url = get_settings().llm_base_url

    @overload
    async def get_response(
        self,
        instructions: Union[str, list],
        template_parameters: Optional[dict] = None,
        llm_temperature: float = 0.7,
        *,
        stream: Literal[True],
    ) -> AsyncIterator[str]: ...

    @overload
    async def get_response(
        self,
        instructions: Union[str, list],
        template_parameters: Optional[dict] = None,
        llm_temperature: float = 0.7,
        *,
        stream: Literal[False] = False,
    ) -> str: ...

    async def get_response(
        self,
        instructions: Union[str, list],
        template_parameters: Optional[dict] = None,
        llm_temperature: float = 0.7,
        stream: bool = False,
    ) -> Union[str, AsyncIterator[str]]:
        """Calls the Chat Completions API and returns the text output."""
        if template_parameters is None:
            template_parameters = {}

        api_key = _get_api_key()
        messages = _build_input(instructions, template_parameters)

        payload: dict = {
            "model": self._model,
            "messages": messages,
            "temperature": llm_temperature,
        }

        logger.debug(
            "🌡️ Temperature: %s | Model: %s | Stream: %s",
            llm_temperature,
            self._model,
            stream,
        )

        if stream:
            return self._stream_response(api_key, payload)

        async with _make_client() as client:
            try:
                resp = await client.post(
                    f"{self._base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                    json=payload,
                )
                resp.raise_for_status()
            except httpx.HTTPStatusError as e:
                _handle_http_error(e)
            except httpx.ConnectError as e:
                raise RuntimeError(f"Falha ao conectar com o LLM: {e}") from e
            except httpx.TimeoutException as e:
                raise RuntimeError(f"Timeout na chamada do LLM: {e}") from e

        return _extract_text(resp.json())

    async def _stream_response(self, api_key: str, payload: dict) -> AsyncIterator[str]:
        """Streams tokens from the Chat Completions API (SSE)."""
        stream_payload = {**payload, "stream": True}
        client = _make_client(timeout_read=300.0)
        try:
            async with client.stream(
                "POST",
                f"{self._base_url.rstrip('/')}/chat/completions",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                json=stream_payload,
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw or raw == "[DONE]":
                        continue
                    try:
                        event = json.loads(raw)
                        # Chat Completions SSE: choices[0].delta.content
                        delta = event.get("choices", [{}])[0].get("delta", {}).get("content", "")
                        if delta:
                            yield delta
                    except json.JSONDecodeError:
                        continue
        finally:
            await client.aclose()


# ==================================================
# 📌 DI Factory
# ==================================================


def get_llm_service() -> LLMService:
    return LLMService()


LLMServiceDep = Annotated[LLMService, Depends(get_llm_service)]



