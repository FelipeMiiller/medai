import os
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

# Sinaliza modo de teste para load_config.py carregar .env.test
os.environ.setdefault("PYTEST_CURRENT_TEST", "true")
os.environ.setdefault("APP_ENV", "test")

# Configurar variáveis de ambiente ANTES de qualquer importação
os.environ.setdefault("LLM_API_KEY", "fake-llm-key-for-tests")
os.environ.setdefault("LLM_BASE_URL", "https://fake-llm-url.com/v1")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")

from main import app


@pytest.fixture(scope="session")
def client():
    """Cliente de teste reutilizável para todos os testes."""
    return TestClient(app)


@pytest.fixture()
def mock_llm():
    """Mocka o LLM em todos os testes para evitar chamadas reais à API."""
    with patch(
        "src.common.utils.llm.LLMService.get_response",
        new_callable=AsyncMock,
        return_value="Resposta LLM mockada",
    ):
        yield

