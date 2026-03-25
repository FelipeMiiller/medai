
# MedIA — Backend
## 📄 Licença

Este projeto está licenciado sob os termos da [MIT License](./LICENSE).

Backend da plataforma MedIA, desenvolvido em **Python 3.12** com **FastAPI**. Processa textos clínicos via LangChain + OpenAI/Groq e expõe endpoints para análise médica e chat interativo sobre prontuários.

## 🏗️ Arquitetura

```
src/
├── medical/          # Análise clínica estruturada (POST /medical/analyze)
├── chat/             # Chat interativo sobre prontuário (POST /chat/message/)
├── common/
│   ├── config/       # Settings via pydantic-settings + .env
│   └── utils/        # LLMService (LangChain + ChatOpenAI)
├── prompt_engineering/
│   └── templates/    # medical_analysis.md, medical_chat_system_instructions.md
└── core/             # Lifespan, middlewares, exception handlers
```

## 🔌 Endpoints Principais

| Método | Rota | Descrição |
|--------|------|-----------|
| `POST` | `/medical/analyze` | Analisa texto clínico → retorna resumo, diagnósticos, condutas |
| `POST` | `/chat/message/` | Chat contextualizado com prontuário + análise |
| `GET` | `/health` | Health check |

---

### `POST /medical/analyze`

Recebe o texto clínico composto no frontend (queixa + hipótese + conduta) e retorna uma análise estruturada.

**Request**
```json
{
  "text": "Queixa Principal:\nPaciente masculino, 58 anos, dor torácica em aperto há 2h com irradiação para MSE.\n\nHipótese Diagnóstica:\nIAM com supra de ST.\n\nConduta:\nAAS 300mg VO, heparina IV, cateterismo de urgência."
}
```

> `text` mínimo: 10 caracteres. Os campos Hipótese e Conduta são opcionais — o frontend os inclui somente se preenchidos.

**Response `200`**
```json
{
  "clinical_summary": "Paciente com síndrome coronária aguda e indicação de intervenção imediata.",
  "diagnoses": [
    "IAM com supra de ST (STEMI) — alta probabilidade",
    "Angina instável — diagnóstico diferencial"
  ],
  "treatments": [
    "AAS 300mg VO (dose de ataque)",
    "Heparina não-fracionada IV",
    "Cateterismo cardíaco de urgência"
  ]
}
```

---

### `POST /chat/message/`

Chat interativo contextualizado. O `input_inicial` carrega o prontuário + análise da IA no formato abaixo — gerado automaticamente pelo frontend via `buildContextForChat()`.

**Formato do `input_inicial`**
```
## Prontuário (preenchido pelo médico)

Queixa Principal:
<texto da queixa>

Hipótese Diagnóstica:
<texto da hipótese>          ← omitido se não preenchido

Conduta:
<texto da conduta>            ← omitido se não preenchido

---

## Análise Clínica (gerada por IA)

Resumo Clínico:
<clinical_summary>

Possíveis Diagnósticos:
- <diagnosis 1>
- <diagnosis 2>

Condutas / Tratamentos:
- <treatment 1>
- <treatment 2>
```

> A seção `## Análise Clínica` só é incluída se a análise já foi realizada na sessão.

**Request**
```json
{
  "input_inicial": "## Prontuário (preenchido pelo médico)\n\nQueixa Principal:\n...",
  "user_message": "Quais exames devo solicitar?",
  "history": [
    { "role": "user", "content": "Pergunta anterior" },
    { "role": "assistant", "content": "Resposta anterior" }
  ],
  "llm_temperature": 0.5,
  "system_template": "medical_chat_system_instructions",
  "context_label": "PRONTUÁRIO"
}
```

**Response `200`**
```json
{
  "response": "Com base no quadro de IAM com supra de ST...",
  "history": [
    { "role": "user", "content": "Quais exames devo solicitar?" },
    { "role": "assistant", "content": "Com base no quadro..." }
  ]
}
```

**Erros**
| Status | Causa |
|--------|-------|
| `400` | `input_inicial` vazio ou ausente |
| `422` | Schema inválido (ex: `text` < 10 chars) |
| `429` | Rate limit da API do LLM |
| `500` | Erro interno |
| `503` | Circuit breaker aberto (LLM indisponível) |

## 🚀 Como Executar

### Pré-requisitos
- Python 3.12+
- Arquivo `.env` configurado (veja abaixo)

### Setup inicial
```bash
# Criar venv + instalar dependências
make setup

# Apenas instalar dependências (venv já criada)
make install
```

### Desenvolvimento
```bash
make dev          # Inicia servidor em http://localhost:8000
make test         # Executa testes
make lint         # Linting + formatação
make check        # lint + test juntos
```

### Manualmente
```bash
source .venv/bin/activate
python main.py
# ou
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 🔧 Variáveis de Ambiente

Copie `.env.example` para `.env` e preencha:

```bash
cp .env.example .env
```

| Variável | Obrigatória | Descrição |
|----------|------------|------------|
| `LLM_API_KEY` | ✅ | Chave da API (OpenAI ou Groq) |
| `CORS_ALLOWED_ORIGINS` | ✅ | URLs permitidas, separadas por vírgula |
| `APP_ENV` | ⚙️ | Ambiente: `development` \| `test` \| `production` (padrão: `production`) |
| `LLM_BASE_URL` | ⚙️ | Base URL da API (padrão: OpenAI; Groq: `https://api.groq.com/openai/v1`) |
| `LLM_MODEL` | ⚙️ | Modelo a usar (padrão: `gpt-4o-mini`; Groq: `llama-3.3-70b-versatile`) |

> **Groq (gratuito):** gere sua chave em [console.groq.com](https://console.groq.com) e use `LLM_BASE_URL=https://api.groq.com/openai/v1`

## 🤖 Stack de IA

- **LangChain** (`langchain-openai`) com `ChatOpenAI`
- **Structured output** via `with_structured_output()` — usa `json_schema` (OpenAI) ou `json_mode` (Groq) automaticamente
- **Prompts** em arquivos `.md` com front matter YAML em `src/prompt_engineering/templates/`
- Compatível com qualquer provider OpenAI-compatible

## 📋 Documentação Interativa

Com o servidor rodando:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
make lint

# Formatação de código
make format
```

### Outros Comandos

```bash
# Ver todos os comandos disponíveis
make help

# Limpeza de arquivos temporários
make clean
```

- **Linux/macOS**: uvloop disponível e recomendado
- **Windows**: uvloop não compatível, usa asyncio automaticamente
- **PyPy**: uvloop não compatível

**Recomendação:** Use `--loop auto` (padrão) ou omita o parâmetro. O uvicorn detectará automaticamente o uvloop e o usará para melhor performance quando disponível.

 pytest -v
 pytest -v --maxfail=1 --disable-warnings
 



