"""
Custom exceptions padronizadas com diferenciação de HTTP status codes.
Facilita retry logic e observabilidade.

Suporta dois formatos de detail para integração com Sonner (frontend):
1. String simples: "Erro ao processar"
2. Dicionário: {"message": "Erro", "description": "Detalhes específicos"}
"""

from typing import Any, Dict, Optional, Union

from fastapi import HTTPException, status


class StandardHTTPException(HTTPException):
    """
    Base para exceções HTTP padronizadas.

    Suporta dois formatos de detail:
    - String simples: Para compatibilidade retroativa
    - Dict com message/description: Para notificações Sonner no frontend

    Exemplo:
        # Formato simples
        raise BusinessLogicError(detail="Arquivo inválido")

        # Formato Sonner (toast.error com description)
        raise BusinessLogicError(
            detail={"message": "Upload Falhou", "description": "Formato de arquivo não suportado"}
        )
    """

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(
        self,
        detail: Union[str, Dict[str, str]],
        headers: Optional[Dict[str, Any]] = None,
    ) -> None:
        # Se detail for dict, validar estrutura esperada pelo Sonner
        if isinstance(detail, dict):
            if "message" not in detail:
                raise ValueError("Dict detail must contain 'message' key")
            # description é opcional
            if "description" in detail and not isinstance(detail["description"], str):
                raise ValueError("'description' must be a string")

        super().__init__(status_code=self.status_code, detail=detail, headers=headers)


class RateLimitError(StandardHTTPException):
    """
    429 - Rate limit excedido (retryable após delay)

    Indica que o cliente excedeu o limite de requisições permitido.
    Cliente deve aguardar antes de tentar novamente.
    """

    status_code = status.HTTP_429_TOO_MANY_REQUESTS


class ServiceUnavailableError(StandardHTTPException):
    """
    503 - Serviço temporariamente indisponível (retryable)

    Indica que o serviço está temporariamente indisponível.
    Geralmente causado por sobrecarga, manutenção ou circuit breaker aberto.
    """

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


class BadGatewayError(StandardHTTPException):
    """
    502 - Erro em serviço upstream (retryable)

    Indica que um serviço upstream retornou erro.
    Cliente pode tentar novamente após breve delay.
    """

    status_code = status.HTTP_502_BAD_GATEWAY


class GatewayTimeoutError(StandardHTTPException):
    """
    504 - Timeout em serviço upstream (não retryable)

    Indica que um serviço upstream não respondeu a tempo.
    Cliente NÃO deve fazer retry automático (pode causar duplicação).
    """

    status_code = status.HTTP_504_GATEWAY_TIMEOUT


class BusinessLogicError(StandardHTTPException):
    """
    400 - Erro de validação/lógica de negócio (não retryable)

    Indica erro na lógica de negócio ou validação de dados.
    Cliente NÃO deve fazer retry (erro persistirá).
    """

    status_code = status.HTTP_400_BAD_REQUEST
