import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parents[3]

_is_test = os.getenv("PYTEST_CURRENT_TEST") is not None

ENV_FILE_PATH = BACKEND_ROOT / (".env.test" if _is_test else ".env")
logger.debug("Carregando configurações de: %s", ENV_FILE_PATH)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    environment: Literal["development", "test", "production"] = Field(
        default="production",
        validation_alias=AliasChoices("APP_ENV"),
    )

    cors_origins_raw: str = Field(
        default="http://localhost:8000",
        validation_alias=AliasChoices("CORS_ALLOWED_ORIGINS"),
    )

    llm_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_API_KEY"),
    )

    llm_model: str = Field(
        default="gllama-3.3-70b-versatile", validation_alias=AliasChoices("LLM_MODEL")
    )

    llm_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias=AliasChoices("LLM_BASE_URL"),
    )

    @property
    def cors_allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()







