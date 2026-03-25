"""
Medical Routers - Endpoint de análise de texto clínico com IA.
"""

import logging

from fastapi import APIRouter, HTTPException, status
from openai import AuthenticationError, RateLimitError

from .medical_services import MedicalServiceDep
from .models.schemas import MedicalAnalyzeRequest, MedicalAnalyzeResponse

router = APIRouter(prefix="/medical", tags=["Medical AI"])
logger = logging.getLogger(__name__)


@router.post("/analyze", response_model=MedicalAnalyzeResponse)
async def analyze_medical_text(request: MedicalAnalyzeRequest, medical_svc: MedicalServiceDep):
    """
    Analisa um texto clínico e retorna estrutura com:
    - Resumo clínico
    - Possíveis diagnósticos mencionados
    - Condutas/tratamentos mencionados
    """
    try:
        return await medical_svc.analyze_text(request.text)
    except RateLimitError as exc:
        logger.error("OpenAI quota/rate limit atingido: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Cota da API OpenAI excedida. Verifique o plano e faturamento em platform.openai.com.",
        ) from exc
    except AuthenticationError as exc:
        logger.error("Erro de autenticação OpenAI: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Chave de API OpenAI inválida ou não configurada.",
        ) from exc
    except Exception as exc:
        logger.exception("Erro ao analisar texto médico: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao processar texto clínico. Tente novamente.",
        ) from exc
