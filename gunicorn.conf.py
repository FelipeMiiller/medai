import multiprocessing
import os

# ========================================
# Configuração Gunicorn 
# ========================================
# Este arquivo configura o Gunicorn para servir a aplicação FastAPI
# via UvicornWorker (ASGI). Usado pelo supervisord.conf.
# ========================================

# Bind address (escuta em todas as interfaces)
bind = "0.0.0.0:5000"

# Workers: Para Fargate 2 vCPU, usar 4-5 workers
# Fórmula: (2 × CPU) + 1 = 5, mas 4 é mais conservador
# Pode ser sobrescrito via env var GUNICORN_WORKERS
workers = int(os.getenv("GUNICORN_WORKERS", "4"))

# Worker class: UvicornWorker para suporte ASGI (FastAPI)
worker_class = "uvicorn.workers.UvicornWorker"

# Worker connections (por worker)
worker_connections = 1000

# Timeouts críticos
# ⚠️ IMPORTANTE: timeout deve ser ≤ nginx proxy_read_timeout (1800s)
timeout = 1800  # 30 minutos - alinhado com nginx.conf
graceful_timeout = 30  # Tempo para worker terminar requests em graceful shutdown
keepalive = 5  # Keep-alive connections

# Evitar memory leak em workers de longa execução
# Worker é reciclado após N requests (com jitter para evitar restart simultâneo)
max_requests = 1000
max_requests_jitter = 200  # Variação aleatória: 1000 ± 200 requests

# Logging para stdout/stderr (compatível com Docker)
accesslog = "-"  # stdout
errorlog = "-"  # stderr
loglevel = os.getenv("GUNICORN_LOGLEVEL", "debug").lower()
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Otimizações para ASGI + proxy reverso (Nginx)
forwarded_allow_ips = "*"  # Confiar em todos os IPs (Nginx faz validação)
proxy_protocol = False  # Desativado, Nginx usa headers X-Forwarded

# Nome de processo visível no ps/top
proc_name = "api"

# Backlog (fila de conexões pendentes antes de aceitar)
backlog = 2048

# Preload app (carrega código antes de fork workers)
# ⚠️ CUIDADO: Não compatível com código que cria recursos por worker
# Desativado por segurança para não compartilhar conexões HTTP/DB
preload_app = False

# Thread pool para operações bloqueantes (se usar threads)
# ✅ Removido threads=1 - UvicornWorker gerencia concorrência internamente via asyncio
# Não é necessário configurar threads explicitamente para ASGI workers
# threads = 1  # Comentado - deixar uvicorn gerenciar

# Daemon mode (False para Docker/supervisord)
daemon = False

# PID file (não necessário com supervisord)
pidfile = None

# User/Group (rodado como root no Docker, não recomendado alterar)
# user = "gunicorn"
# group = "gunicorn"
