import pytest

from src.common.config.load_config import Settings, get_settings


def test_get_settings_returns_same_instance():
    """get_settings() é lru_cached — deve retornar o mesmo objeto."""
    assert get_settings() is get_settings()


def test_llm_key_field_defaults_to_none():
    """O campo llm_key deve ter None como valor padrão."""
    field = Settings.model_fields["llm_key"]
    assert field.default is None


class TestSettingsEnvVars:
    """Verifica que Settings lê corretamente cada variável de ambiente."""

    def test_reads_app_env_development(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "development")
        assert Settings().environment == "development"

    def test_reads_app_env_production(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "production")
        assert Settings().environment == "production"

    def test_reads_app_env_test(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "test")
        assert Settings().environment == "test"

    def test_reads_llm_api_key(self, monkeypatch):
        monkeypatch.setenv("LLM_API_KEY", "my-secret-key")
        assert Settings().llm_key == "my-secret-key"

    def test_reads_llm_base_url(self, monkeypatch):
        monkeypatch.setenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
        assert Settings().llm_base_url == "https://api.groq.com/openai/v1"

    def test_reads_llm_model(self, monkeypatch):
        monkeypatch.setenv("LLM_MODEL", "gpt-4o")
        assert Settings().llm_model == "gpt-4o"

    def test_reads_cors_allowed_origins(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://example.com")
        assert Settings().cors_origins_raw == "http://example.com"


class TestCorsAllowedOrigins:
    """Verifica a propriedade cors_allowed_origins."""

    def test_single_origin(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
        assert Settings().cors_allowed_origins == ["http://localhost:3000"]

    def test_multiple_origins_split_by_comma(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.com,http://b.com")
        assert Settings().cors_allowed_origins == ["http://a.com", "http://b.com"]

    def test_strips_whitespace_around_origins(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.com , http://b.com")
        assert Settings().cors_allowed_origins == ["http://a.com", "http://b.com"]

    def test_ignores_empty_entries(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.com,,http://b.com")
        assert Settings().cors_allowed_origins == ["http://a.com", "http://b.com"]


class TestEnvironmentProperties:
    """Verifica as propriedades is_production e is_development."""

    def test_is_production_true_when_production(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "production")
        s = Settings()
        assert s.is_production is True
        assert s.is_development is False

    def test_is_development_true_when_development(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "development")
        s = Settings()
        assert s.is_development is True
        assert s.is_production is False

    def test_test_env_is_neither_prod_nor_dev(self, monkeypatch):
        monkeypatch.setenv("APP_ENV", "test")
        s = Settings()
        assert s.is_production is False
        assert s.is_development is False