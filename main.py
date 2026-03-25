import logging

from fastapi import FastAPI

from src.core.exception_handlers import register_exception_handlers
from src.core.lifespan import lifespan
from src.core.middlewares import register_middlewares


# ======================================================
# 🧾 Logging
# ======================================================


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )


setup_logging()
logger = logging.getLogger(__name__)


# ======================================================
# 🏭 App Factory
# ======================================================


def create_app() -> FastAPI:
    app = FastAPI(
        title=" API",
        description="API para  chat com LLM",
        version="1.2.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    register_middlewares(app)
    register_exception_handlers(app)

    # ==================================================
    # 🔗 Routers
    # ==================================================

    from src.core.app_routers import router as app_router
    from src.core.router import routers

    app.include_router(app_router)
    app.include_router(routers)

    return app


# ======================================================
# 🚀 App instance
# ======================================================

app = create_app()

# ======================================================
# ▶️ Execução direta (DEV only)
# ======================================================

if __name__ == "__main__":
    # ⚠️ ATENÇÃO: Este bloco é apenas para desenvolvimento local!
    # Em produção, use Gunicorn: gunicorn main:app -c gunicorn.conf.py
    import uvicorn

    logger.info("🔧 Rodando em modo desenvolvimento (uvicorn direto)")
    logger.info("⚠️ Para produção, use: gunicorn main:app -c gunicorn.conf.py")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="debug",
        access_log=True,
    )
