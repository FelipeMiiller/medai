import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.common.config.load_config import get_settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup e shutdown da aplicação."""
    settings = get_settings()
    logger.info("🚀 MedIA API iniciada")
    logger.info("🐍 Python: %s", sys.version.split()[0])
    logger.info("🌍 Environment: %s", settings.environment)

    try:
        loop = asyncio.get_running_loop()
        loop_class = f"{loop.__class__.__module__}.{loop.__class__.__name__}"
        logger.info("⚡ Event loop: %s", loop_class)
        logger.info("✅ uvloop ativo: %s", "uvloop" in loop.__class__.__module__)
    except RuntimeError:
        logger.info("⚠️ Event loop ainda não disponível")

    yield

    logger.info("👋 MedIA API finalizada")
