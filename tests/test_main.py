import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from main import app


# ===============================
# TESTE DA ROTA ROOT
# ===============================
def test_root(client):
    response = client.get("/")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "MedIA API rodando 🚀"}


@pytest.mark.asyncio
async def test_health_check(monkeypatch):
    # Mock da função helpers.get_ram_usage - retorna float como esperado
    def mock_get_ram_usage():
        return 42.0

    # Aplica o mock no local correto (onde é importado em main.py)
    monkeypatch.setattr(
        "src.core.helpers.get_ram_usage", mock_get_ram_usage
    )  # Cria cliente para fazer requisições assíncronas
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://test") as ac:
        response = await ac.get("/health")

    # Valida resposta HTTP
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    # Valida conteúdo da resposta atualizada
    assert data["status"] == "healthy"
    assert data["version"] == "1.2.0"
    assert "timestamp" in data
    assert "runtime" in data
    assert "python" in data["runtime"]
    assert data["runtime"]["python"].startswith("3.1")  # Verifica se é Python 3.10 >
    assert data["runtime"]["platform"] == "Linux"
    assert "services" in data
    assert data["services"]["api"] == "healthy"
    assert data["services"]["llm"] == "available"
    assert "resources" in data
    assert data["resources"]["ram_usage"] == "42MB"
