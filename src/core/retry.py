"""
Retry logic diferenciado usando tenacity.
Apenas erros temporários/recuperáveis devem ter retry automático.
"""

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.core.errors import BadGatewayError, RateLimitError, ServiceUnavailableError

# ======================================================
# Decorador de Retry para Chamadas Externas
# ======================================================

# Retry apenas para erros temporários/recuperáveis
resilient_retry = retry(
    retry=retry_if_exception_type(
        (
            RateLimitError,  # 429 - Retry após rate limit
            ServiceUnavailableError,  # 503 - Serviço temporariamente indisponível
            BadGatewayError,  # 502 - Erro upstream temporário
        )
    ),
    stop=stop_after_attempt(3),  # Máximo 3 tentativas
    wait=wait_exponential(multiplier=1, min=4, max=10),  # Exponential backoff: 4s, 8s, 10s
    reraise=True,  # Re-raise exceção após todas as tentativas
)


# ======================================================
# Exemplo de Uso
# ======================================================
#
# from src.common.utils.retry import resilient_retry
#
# @resilient_retry
# async def call_external_api(url: str):
#     """Retry automático apenas para erros recuperáveis"""
#     response = await http_client.get(url, timeout=30)
#     response.raise_for_status()
#     return response.json()
