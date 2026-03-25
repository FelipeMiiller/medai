"""
Observability: Métricas Prometheus e logging estruturado.
"""

import logging
from typing import Dict

from prometheus_client import Counter, Gauge, Histogram

logger = logging.getLogger(__name__)

# ======================================================
# Métricas Prometheus
# ======================================================

# Contador de requisições HTTP
http_requests_total = Counter(
    "http_requests_total",
    "Total de requisições HTTP",
    ["method", "endpoint", "status_code"],
)

# Duração das requisições HTTP
http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "Duração das requisições HTTP em segundos",
    ["method", "endpoint"],
)

# Estado dos circuit breakers
circuit_breaker_state = Gauge(
    "circuit_breaker_state",
    "Estado do circuit breaker (0=closed, 1=open, 2=half-open)",
    ["breaker_name"],
)

# Contador de chamadas LLM
llm_calls_total = Counter(
    "llm_calls_total", "Total de chamadas LLM", ["service", "model", "status"]
)

# Duração das chamadas LLM
llm_call_duration_seconds = Histogram(
    "llm_call_duration_seconds",
    "Duração das chamadas LLM em segundos",
    ["service", "model"],
)


# ======================================================
# Funções de Atualização de Métricas
# ======================================================


def update_circuit_breaker_metrics() -> None:
    """Atualiza métricas de circuit breakers"""
    from .circuit_breakers import llm_breaker, oidc_breaker, transcribe_breaker

    state_map: Dict[str, int] = {"closed": 0, "open": 1, "half-open": 2}

    for breaker in [transcribe_breaker, llm_breaker, oidc_breaker]:
        state_value = state_map.get(breaker.current_state, 0)
        circuit_breaker_state.labels(breaker_name=breaker.name).set(state_value)
