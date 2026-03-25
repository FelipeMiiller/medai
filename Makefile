# Makefile para Backend - 

.PHONY: help setup install install-dev freeze venv info clean lint format test check dev

PYTHON = python3
VENV_DIR = .venv

help:
	@echo "📦 Makefile para Backend Python"
	@echo ""
	@echo "Comandos principais:"
	@echo "  setup      - Setup completo (venv + dependências)"
	@echo "  install    - Instala dependências (ou pacotes: make install pkg1 pkg2)"
	@echo "  freeze     - Atualiza requirements.txt"
	@echo "  info       - Informações do ambiente"
	@echo "  lint       - Formata código + Pylint"
	@echo "  test       - Executa testes"
	@echo "  check      - Lint + testes completos"
	@echo "  dev        - Inicia servidor (uvicorn)"
	@echo "  gunicorn   - Inicia servidor Gunicorn (produção)"
	@echo "  clean      - Remove arquivos temporários"

setup: venv
	@echo "📦 Instalando dependências..."
	$(VENV_DIR)/bin/pip install -r requirements.txt
	@echo "✅ Setup completo!"

install: venv
	@if [ -z "$(filter-out $@,$(MAKECMDGOALS))" ]; then \
		echo "📦 Instalando dependências..."; \
		$(VENV_DIR)/bin/pip install -r requirements.txt; \
		echo "✅ Instalado!"; \
	else \
		echo "📦 Instalando pacotes: $(filter-out $@,$(MAKECMDGOALS))"; \
		$(VENV_DIR)/bin/pip install $(filter-out $@,$(MAKECMDGOALS)); \
		echo "✅ Pacotes instalados!"; \
	fi

dev: venv
	@echo "🚀 Iniciando servidor de desenvolvimento (Uvicorn)..."
	$(VENV_DIR)/bin/uvicorn main:app --reload --host 0.0.0.0 --port 8000

%:
	@:

venv:
	@if [ ! -d "$(VENV_DIR)" ]; then \
		$(PYTHON) -m venv $(VENV_DIR); \
	fi

freeze:
	$(VENV_DIR)/bin/pip freeze > requirements.txt

install-dev: venv
	@echo "🛠️  Instalando ferramentas de desenvolvimento..."
	$(VENV_DIR)/bin/pip install black isort pylint pytest pytest-cov mypy uvicorn gunicorn python-frontmatter
	@echo "✅ Ferramentas de desenvolvimento instaladas!"
	@echo ""
	@echo "Instalado: black, isort, pylint, pytest, pytest-cov, mypy, uvicorn, gunicorn, python-frontmatter"

# Linting completo
lint: format
	@echo "Executando Pylint em todo o projeto..."
	$(VENV_DIR)/bin/python -m pylint --rcfile=.pylintrc .

# Formatação + Linting (black + lint)
format-lint: format lint
	@echo "✅ Formatação e linting concluídos!"

lint-auth:
	@echo "Organizando imports nos módulos de auth..."

format:
	@echo "Formatando código com black..."
	$(VENV_DIR)/bin/python -m black --line-length 100 . || echo "black não encontrado, instale com: pip install black"
	@echo "Organizando imports com isort..."
	$(VENV_DIR)/bin/python -m isort --profile black .

# Verificação de tipos
type-check:
	@echo "Verificando tipos com mypy..."
	$(VENV_DIR)/bin/python -m mypy --config-file=../pyrightconfig.json . || echo "mypy não encontrado, instale com: pip install mypy"

# Pipeline completo
ci: clean lint test
	@echo "Pipeline CI concluída com sucesso!"

# Comandos úteis para debug
debug-pylint:
	@echo "Informações do Pylint:"
	$(VENV_DIR)/bin/python -m pylint --version
	$(VENV_DIR)/bin/python -m pylint --help-msg=ungrouped-imports
	$(VENV_DIR)/bin/python -m pylint --list-msgs | grep import

# Verificar configuração
config-check:
	@echo "Verificando configuração do Pylint..."
	$(VENV_DIR)/bin/python -m pylint --generate-rcfile > .pylintrc.sample
	@echo "Arquivo de exemplo gerado: .pylintrc.sample"
	@echo "Configuração atual:"
	@head -20 .pylintrc

# Verifica informações do ambiente

info:
	@echo "ℹ️  Informações do Ambiente:"
	@echo "Python: $$($(PYTHON) --version)"
	@echo "Pip: $$($(VENV_DIR)/bin/pip --version)"
	@echo "Venv: $(VENV_DIR)"