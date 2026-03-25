"""
Router principal
Agrega todos os endpoints
"""

from fastapi import APIRouter
from src.chat import chat_routers
from src.medical import medical_routers
from src.core import app_routers


# ==================================================
# 📌 Routers
# ==================================================
routers = APIRouter()
routers.include_router(app_routers.router)
routers.include_router(chat_routers.router)
routers.include_router(medical_routers.router)
