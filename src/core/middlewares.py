"""
Middlewares da aplicação
Centraliza o registro de todos os middlewares do FastAPI
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.common.config.load_config import get_settings


def register_middlewares(app: FastAPI) -> None:
    """Registra todos os middlewares globais na aplicação."""

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
