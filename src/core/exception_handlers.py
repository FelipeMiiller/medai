"""
Exception handlers globais da aplicação
Centraliza o registro de todos os handlers de exceção do FastAPI
"""

import logging

import pybreaker
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from src.core.errors import (
    BadGatewayError,
    BusinessLogicError,
    GatewayTimeoutError,
    RateLimitError,
    ServiceUnavailableError,
)

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Registra todos os exception handlers globais na aplicação."""

    @app.exception_handler(pybreaker.CircuitBreakerError)
    async def circuit_breaker_handler(
        request: Request, exc: pybreaker.CircuitBreakerError
    ) -> JSONResponse:
        """503 - Circuit breaker aberto - serviço temporariamente indisponível"""
        logger.error(
            "🔴 Circuit Breaker aberto: %s - %s", request.url.path, exc.__class__.__name__
        )
        return JSONResponse(
            status_code=503,
            content={
                "error": "service_unavailable",
                "message": "Serviço temporariamente indisponível devido a falhas repetidas",
                "retryable": True,
                "circuit_breaker": "open",
            },
            headers={"Retry-After": "30"},
        )

    @app.exception_handler(RateLimitError)
    async def rate_limit_handler(request: Request, exc: RateLimitError) -> JSONResponse:
        """429 - Rate limit excedido"""
        logger.warning("Rate limit: %s - %s", request.url.path, exc.detail)
        return JSONResponse(
            status_code=429,
            content={
                "error": "rate_limit_exceeded",
                "message": exc.detail,
                "retry_after": 60,
            },
            headers={"Retry-After": "60"},
        )

    @app.exception_handler(ServiceUnavailableError)
    async def service_unavailable_handler(
        request: Request, exc: ServiceUnavailableError
    ) -> JSONResponse:
        """503 - Serviço temporariamente indisponível"""
        logger.error("Service unavailable: %s - %s", request.url.path, exc.detail)
        return JSONResponse(
            status_code=503,
            content={
                "error": "service_unavailable",
                "message": exc.detail,
                "retryable": True,
            },
        )

    @app.exception_handler(BadGatewayError)
    async def bad_gateway_handler(request: Request, exc: BadGatewayError) -> JSONResponse:
        """502 - Erro em serviço upstream"""
        logger.error("Bad gateway: %s - %s", request.url.path, exc.detail)
        return JSONResponse(
            status_code=502,
            content={
                "error": "bad_gateway",
                "message": exc.detail,
                "retryable": True,
            },
        )

    @app.exception_handler(GatewayTimeoutError)
    async def gateway_timeout_handler(
        request: Request, exc: GatewayTimeoutError
    ) -> JSONResponse:
        """504 - Timeout em serviço upstream"""
        logger.error("Gateway timeout: %s - %s", request.url.path, exc.detail)
        return JSONResponse(
            status_code=504,
            content={
                "error": "gateway_timeout",
                "message": exc.detail,
                "retryable": False,
            },
        )

    @app.exception_handler(BusinessLogicError)
    async def business_logic_handler(
        request: Request, exc: BusinessLogicError
    ) -> JSONResponse:
        """400 - Erro de validação/lógica de negócio"""
        logger.warning("Business logic error: %s - %s", request.url.path, exc.detail)
        return JSONResponse(
            status_code=400,
            content={
                "error": "business_logic_error",
                "message": exc.detail,
                "retryable": False,
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        """Handler global para HTTPException que transforma detail estruturado"""
        if isinstance(exc.detail, dict) and "message" in exc.detail:
            error_type_map = {
                400: "bad_request",
                401: "unauthorized",
                403: "forbidden",
                404: "not_found",
                422: "validation_error",
            }
            error_type = error_type_map.get(exc.status_code, "http_error")

            logger.warning(
                "HTTP %s: %s - %s",
                exc.status_code,
                request.url.path,
                exc.detail.get("message", ""),
            )

            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": error_type,
                    "message": exc.detail,
                    "retryable": False,
                },
            )

        logger.warning("HTTP %s: %s - %s", exc.status_code, request.url.path, exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )
