"""
App routers - Health checks e rotas gerais
"""

import platform
import sys
from datetime import datetime, timezone

from fastapi import APIRouter

from src.core import helpers

router = APIRouter(tags=["App"])


# ==================================================
# 📌 Rotas
# ==================================================


@router.get("/health")
async def health_check():
    ram_usage = helpers.get_ram_usage()
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.2.0",
        "runtime": {
            "python": sys.version.split()[0],
            "platform": platform.system(),
            "arch": platform.machine(),
            "implementation": platform.python_implementation(),
        },
        "services": {
            "api": "healthy",
            "llm": "available",
        },
        "resources": {"ram_usage": f"{ram_usage:.0f}MB"},
    }


@router.get("/")
async def root():
    return {"message": "MedIA API rodando 🚀"}
