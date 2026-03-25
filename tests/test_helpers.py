"""
Testes unitários para common/utils/helpers.py
Cobertura de: escape_markdown, markdown_stream, get_ram_usage
"""

import sys
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from src.core.helpers import get_ram_usage


class TestGetRamUsage:
    """Testes da função get_ram_usage"""

    @pytest.mark.skipif(sys.platform == "win32", reason="RAM usage não suportado no Windows")
    def test_get_ram_usage_unix(self):
        """Deve retornar uso de RAM em sistemas Unix"""
        with patch("resource.getrusage") as mock_getrusage:
            mock_usage = Mock()
            mock_usage.ru_maxrss = 102400  # 100 MB em KB
            mock_getrusage.return_value = mock_usage

            result = get_ram_usage()

            assert result == 100.0  # 102400 / 1024 = 100

    @pytest.mark.skipif(sys.platform != "win32", reason="Teste específico para Windows")
    def test_get_ram_usage_windows(self):
        """Deve retornar 0.0 no Windows"""
        result = get_ram_usage()
        assert result == 0.0

    @pytest.mark.skipif(sys.platform == "win32", reason="Teste específico para Unix")
    def test_get_ram_usage_different_values(self):
        """Deve calcular corretamente diferentes valores de RAM"""
        test_cases = [
            (1024, 1.0),  # 1 MB
            (5120, 5.0),  # 5 MB
            (51200, 50.0),  # 50 MB
            (512000, 500.0),  # 500 MB
        ]

        for kb_value, expected_mb in test_cases:
            with patch("resource.getrusage") as mock_getrusage:
                mock_usage = Mock()
                mock_usage.ru_maxrss = kb_value
                mock_getrusage.return_value = mock_usage

                result = get_ram_usage()
                assert result == expected_mb
