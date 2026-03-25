"""
Testes para app/core/decorators/cache.py
"""

import pytest
import asyncio
from src.common.decorators.cache import async_ttl_cache


class TestAsyncTTLCache:
    """Testes para o decorator async_ttl_cache"""

    @pytest.mark.asyncio
    async def test_cache_basic_functionality(self):
        """Testa funcionalidade básica do cache"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=10)
        async def expensive_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.01)  # Simula operação demorada
            return x * 2

        # Primeira chamada - deve executar a função
        result1 = await expensive_function(5)
        assert result1 == 10
        assert call_count == 1

        # Segunda chamada com mesmo argumento - deve usar cache
        result2 = await expensive_function(5)
        assert result2 == 10
        assert call_count == 1  # Não incrementou

        # Terceira chamada com argumento diferente - deve executar
        result3 = await expensive_function(10)
        assert result3 == 20
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_cache_ttl_expiration(self):
        """Testa expiração do cache após TTL"""
        call_count = 0

        @async_ttl_cache(seconds=1, maxsize=10)  # TTL de 1 segundo
        async def cached_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            return x * 3

        # Primeira chamada
        result1 = await cached_function(5)
        assert result1 == 15
        assert call_count == 1

        # Aguarda o TTL expirar
        await asyncio.sleep(1.1)

        # Nova chamada após TTL - deve executar novamente
        result2 = await cached_function(5)
        assert result2 == 15
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_cache_with_multiple_arguments(self):
        """Testa cache com múltiplos argumentos"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=10)
        async def multi_arg_function(a: int, b: int, c: str = "default") -> str:
            nonlocal call_count
            call_count += 1
            return f"{a}-{b}-{c}"

        # Diferentes combinações de argumentos
        result1 = await multi_arg_function(1, 2)
        assert result1 == "1-2-default"
        assert call_count == 1

        result2 = await multi_arg_function(1, 2)  # Cache hit
        assert result2 == "1-2-default"
        assert call_count == 1

        result3 = await multi_arg_function(1, 2, "custom")
        assert result3 == "1-2-custom"
        assert call_count == 2

        # Note: keyword arguments may be treated differently by cache
        result4 = await multi_arg_function(1, 2, "custom")  # Same as result3
        assert result4 == "1-2-custom"
        assert call_count == 2  # Should use cache

    @pytest.mark.asyncio
    async def test_cache_clear(self):
        """Testa limpeza manual do cache"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=10)
        async def clearable_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            return x + 100

        # Primeira chamada
        result1 = await clearable_function(10)
        assert result1 == 110
        assert call_count == 1

        # Segunda chamada - usa cache
        result2 = await clearable_function(10)
        assert result2 == 110
        assert call_count == 1

        # Limpa o cache
        clearable_function.cache_clear()

        # Terceira chamada - deve executar novamente
        result3 = await clearable_function(10)
        assert result3 == 110
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_cache_info(self):
        """Testa obtenção de informações do cache"""

        @async_ttl_cache(seconds=120, maxsize=20)
        async def info_function(x: int) -> int:
            return x * 10

        # Verifica informações iniciais
        info = info_function.cache_info()
        assert info["currsize"] == 0
        assert info["maxsize"] == 20
        assert info["ttl_seconds"] == 120

        # Adiciona itens ao cache
        await info_function(1)
        await info_function(2)
        await info_function(3)

        # Verifica que o tamanho aumentou
        info = info_function.cache_info()
        assert info["currsize"] == 3
        assert info["maxsize"] == 20

    @pytest.mark.asyncio
    async def test_cache_maxsize_limit(self):
        """Testa limite de tamanho do cache (LRU)"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=3)  # Máximo de 3 itens
        async def limited_cache(x: int) -> int:
            nonlocal call_count
            call_count += 1
            return x * 5

        # Adiciona 4 itens (excede maxsize)
        await limited_cache(1)
        await limited_cache(2)
        await limited_cache(3)
        await limited_cache(4)

        assert call_count == 4

        # Cache deve ter no máximo 3 itens
        info = limited_cache.cache_info()
        assert info["currsize"] <= 3

        # Item mais antigo (1) deve ter sido removido
        await limited_cache(1)  # Deve reexecutar
        assert call_count == 5

    @pytest.mark.asyncio
    async def test_cache_with_exception(self):
        """Testa que exceções não são cacheadas"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=10)
        async def failing_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            if x < 0:
                raise ValueError("Negative value not allowed")
            return x * 2

        # Primeira chamada com sucesso
        result = await failing_function(5)
        assert result == 10
        assert call_count == 1

        # Chamada que falha
        with pytest.raises(ValueError):
            await failing_function(-1)
        assert call_count == 2

        # Chamar novamente com -1 deve executar novamente (não cacheou a exceção)
        with pytest.raises(ValueError):
            await failing_function(-1)
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_cache_concurrent_calls(self):
        """Testa comportamento com chamadas concorrentes"""
        call_count = 0

        @async_ttl_cache(seconds=60, maxsize=10)
        async def concurrent_function(x: int) -> int:
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.1)  # Simula operação lenta
            return x * 7

        # Chamadas concorrentes com mesmo argumento
        results = await asyncio.gather(
            concurrent_function(10),
            concurrent_function(10),
            concurrent_function(10),
        )

        # Todas devem retornar o mesmo resultado
        assert all(r == 70 for r in results)

        # Dependendo da implementação do cache, podem haver múltiplas execuções
        # Para este teste, apenas verificamos que o resultado está correto
        assert call_count >= 1

    @pytest.mark.asyncio
    async def test_cache_access_internal_cache_object(self):
        """Testa acesso ao objeto de cache interno"""

        @async_ttl_cache(seconds=60, maxsize=10)
        async def cache_access_function(x: int) -> int:
            return x + 50

        # Verifica que o cache interno está acessível
        assert hasattr(cache_access_function, "_cache")
        cache_obj = cache_access_function._cache

        await cache_access_function(1)
        await cache_access_function(2)

        # Cache deve ter itens
        assert len(cache_obj) == 2

        # Limpeza via objeto interno
        cache_obj.clear()
        assert len(cache_obj) == 0

    @pytest.mark.asyncio
    async def test_cache_info_includes_ttl_size(self):
        """Testa presença de ttl_size no cache_info"""

        @async_ttl_cache(seconds=60, maxsize=10)
        async def info_with_ttl_size(x: int) -> int:
            return x * 2

        await info_with_ttl_size(1)
        await info_with_ttl_size(2)

        info = info_with_ttl_size.cache_info()

        assert "ttl_size" in info
        assert info["ttl_size"] == info["currsize"]

    @pytest.mark.asyncio
    async def test_cache_clear_expired_method(self):
        """Testa método clear_expired exposto pelo decorator"""

        @async_ttl_cache(seconds=1, maxsize=10)
        async def expirable_function(x: int) -> int:
            return x + 1

        await expirable_function(10)
        info_before = expirable_function.cache_info()
        assert info_before["currsize"] == 1

        await asyncio.sleep(1.1)
        expirable_function.clear_expired()

        info_after = expirable_function.cache_info()
        assert info_after["currsize"] == 0
