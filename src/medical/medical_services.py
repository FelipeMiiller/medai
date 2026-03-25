"""
Medical Service — Análise de texto clínico via LangChain + OpenAI/Groq.

Usa ChatOpenAI com structured output para retornar JSON tipado.
Compível com qualquer provider OpenAI-compatible (Groq, OpenAI, etc.).
"""

import logging
from typing import Annotated

import httpx
from fastapi import Depends
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from src.common.config.load_config import get_settings
from src.prompt_engineering.prompt_loader import load_prompt

from .models.schemas import MedicalAnalyzeResponse

logger = logging.getLogger(__name__)


class MedicalService:
    """
    Service responsável pela análise de texto clínico com LangChain + OpenAI.

    Usa structured output para garantir resposta tipada (MedicalAnalyzeResponse).
    """

    def __init__(self) -> None:
        settings = get_settings()

        # Clientes httpx com SSL desabilitado (ambiente com proxy corporativo / cert auto-assinado)
        http_client = httpx.Client(verify=False)
        http_async_client = httpx.AsyncClient(verify=False)

        llm_kwargs: dict = {
            "model": settings.llm_model,
            "base_url": settings.llm_base_url,
            "temperature": 0.1,
            "http_client": http_client,
            "http_async_client": http_async_client,
        }
        if settings.llm_key:
            llm_kwargs["api_key"] = settings.llm_key
        llm = ChatOpenAI(**llm_kwargs)
        # Groq e alguns providers não suportam json_schema (structured output nativo).
        # Nesses casos, json_mode é compatível com qualquer modelo OpenAI-compatible.
        groq_base = "groq.com"
        use_json_mode = groq_base in (settings.llm_base_url or "")
        self._structured_llm = llm.with_structured_output(
            MedicalAnalyzeResponse,
            method="json_mode" if use_json_mode else "json_schema",
        )

    async def analyze_text(self, text: str) -> MedicalAnalyzeResponse:
        """
        Analisa um texto clínico e retorna estrutura com resumo, diagnósticos e condutas.
        """
        template_body = load_prompt("medical_analysis")
        prompt = ChatPromptTemplate.from_template(template_body)
        chain = prompt | self._structured_llm
        result = await chain.ainvoke({"text": text})
        logger.info("✅ Análise médica concluída via LangChain/OpenAI")
        return result


def get_medical_service() -> MedicalService:
    return MedicalService()


MedicalServiceDep = Annotated[MedicalService, Depends(get_medical_service)]
