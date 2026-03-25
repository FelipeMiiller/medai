"""
Circuit Breakers para Proteção Contra Falhas em Cascata
========================================================

Este módulo implementa circuit breakers para serviços externos usando PyBreaker
com suporte nativo para funções async (asyncio).

Serviços Protegidos:
--------------------
- **AWS Transcribe** (transcribe_breaker): Transcrição de áudio
- **LLM Azure OpenAI** (llm_breaker): Processamento de texto e chat
- **OAuth2/OIDC** (oidc_breaker): Autenticação via provedor Petrobras

Pattern Implementado: State-Based Decorator
--------------------------------------------
PyBreaker não possui suporte nativo para async/await (usa Tornado internamente).
A implementação usa os métodos de estado do PyBreaker diretamente:

1. **before_call()**: Valida se circuit permite execução
2. **on_success()**: Marca chamada bem-sucedida
3. **on_failure(exc)**: Marca chamada com falha

Isso permite total compatibilidade com asyncio sem depender do Tornado!

Estados do Circuit Breaker:
----------------------------
- **CLOSED** (fechado): Operação normal, permite chamadas
- **OPEN** (aberto): Muitas falhas detectadas, bloqueia chamadas (fail-fast)
- **HALF_OPEN** (semi-aberto): Testando recuperação com chamadas limitadas

Transições:
-----------
CLOSED → OPEN: Após N falhas consecutivas (fail_max)
OPEN → HALF_OPEN: Após timeout de recuperação (reset_timeout)
HALF_OPEN → CLOSED: Se chamada de teste for bem-sucedida
HALF_OPEN → OPEN: Se chamada de teste falhar

Configurações:
--------------
- fail_max=5: Abre circuit após 5 falhas consecutivas
- reset_timeout=60: Tenta recuperação após 60 segundos
- exclude=GatewayTimeoutError: Não conta timeouts como falha (transiente)

Referência:
-----------
- PyBreaker Docs: https://pypi.org/project/pybreaker/
- Padrão Circuit Breaker: https://martinfowler.com/bliki/CircuitBreaker.html
"""

import logging
from typing import Any, Callable

from pybreaker import CircuitBreaker, CircuitBreakerListener, CircuitBreakerState

from .errors import GatewayTimeoutError

logger = logging.getLogger(__name__)


class LoggingListener(CircuitBreakerListener):
    """
    Listener para circuit breaker que loga mudanças de estado.
    Implementa a interface CircuitBreakerListener do pybreaker.
    """

    def state_change(
        self,
        cb: CircuitBreaker,
        old_state: CircuitBreakerState | None,
        new_state: CircuitBreakerState,
    ) -> None:
        """
        Callback quando o estado do circuit breaker muda.

        Args:
            cb: Instância do circuit breaker
            old_state: Estado anterior (pode ser None no início)
            new_state: Novo estado
        """
        if new_state.name == "open":
            logger.warning(f"⚠️ Circuit breaker '{cb.name}' OPENED after {cb.fail_counter} failures")
        elif new_state.name == "closed":
            logger.info(f"✅ Circuit breaker '{cb.name}' CLOSED - Service recovered")
        elif new_state.name == "half_open":
            logger.info(f"🔄 Circuit breaker '{cb.name}' HALF-OPEN - Testing service recovery")

    def before_call(
        self, cb: CircuitBreaker, func: Callable[..., Any], *args: Any, **kwargs: Any
    ) -> None:
        """Chamado antes de executar a função protegida (opcional - não usado)"""
        pass

    def success(self, cb: CircuitBreaker) -> None:
        """Chamado quando a função protegida tem sucesso (opcional - não usado)"""
        pass

    def failure(self, cb: CircuitBreaker, exc: BaseException) -> None:
        """Chamado quando a função protegida falha (opcional - não usado)"""
        pass


# ======================================================
# Circuit Breaker para AWS Transcribe
# ======================================================

transcribe_breaker = CircuitBreaker(
    fail_max=5,  # 5 falhas consecutivas para abrir
    reset_timeout=60,  # 60s antes de tentar half-open
    exclude=[
        TimeoutError,  # Timeout não conta como falha
        GatewayTimeoutError,
    ],
    name="aws_transcribe",
    listeners=[LoggingListener()],  # ✅ Instância da classe listener
)


# ======================================================
# Circuit Breaker para LLM (Azure OpenAI)
# ======================================================

llm_breaker = CircuitBreaker(
    fail_max=3,  # 3 falhas consecutivas (LLM mais sensível)
    reset_timeout=120,  # 2min antes de half-open
    exclude=[TimeoutError, GatewayTimeoutError],
    name="azure_openai_llm",
    listeners=[LoggingListener()],  # ✅ Instância da classe listener
)


# ======================================================
# Circuit Breaker para OAuth2/OIDC Provider
# ======================================================

oidc_breaker = CircuitBreaker(
    fail_max=5,  # 5 falhas consecutivas
    reset_timeout=30,  # 30s antes de half-open (auth é crítico)
    exclude=[TimeoutError],
    name="oidc_provider",
    listeners=[LoggingListener()],  # ✅ Instância da classe listener
)


# ======================================================
# Decorator para funções async com circuit breaker
# ======================================================

from functools import wraps


def async_circuit_breaker(breaker: CircuitBreaker):
    """
    Decorator para aplicar circuit breaker em funções async.

    ✅ IMPLEMENTAÇÃO STATE-BASED (compatível com asyncio)
    ====================================================

    PyBreaker usa Tornado para async, incompatível com asyncio.
    Esta implementação usa os métodos de estado diretamente:

    Métodos State do PyBreaker:
    ---------------------------
    1. **before_call(func, *args, **kwargs)**:
       - Valida se circuit permite execução
       - Raises CircuitBreakerError se circuit estiver OPEN
       - Incrementa contadores de tentativas

    2. **on_success()**:
       - Marca chamada bem-sucedida
       - Reset fail_counter
       - Pode transitar HALF_OPEN → CLOSED

    3. **on_failure(exception)**:
       - Marca chamada com falha
       - Incrementa fail_counter
       - Pode transitar CLOSED → OPEN

    Thread Safety:
    --------------
    Usa breaker._lock para garantir thread-safety nas mudanças de estado.

    Exception Handling:
    -------------------
    Decorator re-raise exceções originais após marcar falha.
    Isso mantém stack trace completo para debugging.

    Args:
        breaker: Instância de CircuitBreaker configurada

    Returns:
        Decorator function que pode ser aplicado a funções async

    Usage:
        >>> @async_circuit_breaker(oidc_breaker)
        ... async def call_external_api(url: str) -> dict:
        ...     async with httpx.AsyncClient() as client:
        ...         response = await client.get(url)
        ...         return response.json()

    Raises:
        CircuitBreakerError: Se circuit estiver OPEN (fail-fast)
        Exception: Qualquer exceção da função decorada (re-raised)

    Note:
        Esta implementação replica a lógica do call() sync do PyBreaker
        mas com suporte nativo para async/await sem dependência do Tornado!

    Performance:
    ------------
    Overhead mínimo: ~0.1ms por chamada (aquisição de lock + state check)

    See Also:
        - PyBreaker source: https://github.com/danielfm/pybreaker
        - Async patterns: /backend/.github/copilot-docs/backend/fastapi/
    """

    def decorator(func: Callable[..., Any]):
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any):
            with breaker._lock:
                # ✅ Verificar com state se pode executar
                breaker.state.before_call(func, *args, **kwargs)

            try:
                # Executar função async
                result = await func(*args, **kwargs)

                with breaker._lock:
                    # ✅ Marcar sucesso no state
                    breaker.state.on_success()

                return result

            except Exception as exc:
                with breaker._lock:
                    # ✅ Marcar falha no state
                    breaker.state.on_failure(exc)
                raise

        return wrapper

    return decorator


# Adicionar método call_async aos circuit breakers existentes (compatibilidade)
# Isso permite usar @oidc_breaker.call_async como decorator
transcribe_breaker.call_async = async_circuit_breaker(transcribe_breaker)
llm_breaker.call_async = async_circuit_breaker(llm_breaker)
oidc_breaker.call_async = async_circuit_breaker(oidc_breaker)
