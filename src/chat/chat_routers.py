"""
Chat Routers - Endpoints de chat com IA.

Usa dependency injection para ChatService (singleton).
"""

import logging

import pybreaker
from fastapi import APIRouter, HTTPException, status

from .chat_services import ChatServiceDep
from src.core.errors import (
    BusinessLogicError,
    ServiceUnavailableError,
)

from .models.schemas import (
    ChatRequest,
    ChatResponse,
)

router = APIRouter(prefix="/chat", tags=["Chat"])
logger = logging.getLogger(__name__)


@router.post("/message/", response_model=ChatResponse)
async def chat_with_ai(
    request: ChatRequest,
    chat_svc: ChatServiceDep,  # ✅ Dependency injection
):
    """
    Recebe uma mensagem do usuário e devolve resposta baseada no contexto do prontuário.
    """
    # Validação explícita dos campos obrigatórios
    if (
        not request.input_inicial 
        or not isinstance(request.input_inicial , str)
        or not request.input_inicial .strip()
    ):
        raise BusinessLogicError(
            detail={
                "message": "Transcrição Ausente",
                "description": "O campo 'input_inicial ' é obrigatório e deve conter texto válido.",
            }
        )
    if not isinstance(request.history, list):
        raise BusinessLogicError(
            detail={
                "message": "Histórico Inválido",
                "description": "O campo 'history' deve ser uma lista de mensagens (array).",
            }
        )

    try:
        logger.info("💬 Processando chat em modo simples (sem agent/tools)")
        response_text, new_history = await chat_svc.get_chat_response(
            request
        )  # ✅ Usa serviço injetado
        return ChatResponse(response=response_text, history=new_history)

    except pybreaker.CircuitBreakerError:
        logger.error("🔴 Circuit Breaker aberto - LLM temporariamente indisponível")
        raise ServiceUnavailableError(
            detail={
                "message": "IA Temporária Indisponível",
                "description": "Serviço de IA está com falhas consecutivas. Aguarde alguns minutos e tente novamente.",
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("❌ Erro no chat")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "detail": "Erro ao processar mensagem",
                "description": f"Ocorreu um erro inesperado ao gerar resposta: {str(e)}",
            },
        ) from e
