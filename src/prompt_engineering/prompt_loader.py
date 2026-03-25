"""
Utilitário para carregar, validar e renderizar templates de prompts (.txt e .md).

"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import frontmatter
from jinja2 import Environment, StrictUndefined

logger = logging.getLogger(__name__)

# ======== Configuração de diretório de templates ========
# Resolve para backend/prompt_engineering/templates
# prompt_loader.py está em: backend/prompt_engineering/prompt_loader.py
# templates está em: backend/prompt_engineering/templates/
_DEFAULT_DIR = Path(__file__).parent / "templates"
TEMPLATES_DIR: Path = Path(os.getenv("PROMPT_TEMPLATES_DIR", _DEFAULT_DIR)).resolve()

# ======== Regex para extrair bloco de prompt em .md ========
_PROMPT_BLOCK_REGEX = re.compile(r"```prompt\s*([\s\S]*?)```", re.M)

# ======== Estilos suportados ========
STYLE_FSTRING = "fstring"  # {var}
STYLE_JINJA = "jinja"  # {{ var }}
SUPPORTED_STYLES = (STYLE_FSTRING, STYLE_JINJA)


@dataclass(frozen=True)
class PromptTemplate:
    """
    Representa um template de prompt já carregado do disco.

    - body: texto do prompt (sem front matter, pronto para renderização)
    - format: 'fstring' ou 'jinja'
    - params: lista de parâmetros esperados (se vierem do front matter .md; opcional em .txt)
    - meta: metadados opcionais (name, description, version, etc.)
    """

    name: str
    body: str
    format: str
    params: List[str]
    source_path: Path
    meta: Dict[str, object]


class TemplateNotFound(FileNotFoundError):
    pass


def _resolve_template_path(template_name: str) -> Path:
    """
    Resolve o caminho do template tentando .txt e .md.
    """
    candidates = [
        TEMPLATES_DIR / f"{template_name}.txt",
        TEMPLATES_DIR / f"{template_name}.md",
    ]
    for p in candidates:
        if p.exists():
            return p
    # Retorna o primeiro para compor mensagem de erro amigável
    return candidates[0]


def _read_txt(path: Path) -> Tuple[str, Dict[str, object]]:
    """
    Lê um arquivo .txt e retorna (conteúdo, meta vazia).
    """
    content = path.read_text(encoding="utf-8")
    return content.strip(), {}


def _read_md(path: Path) -> Tuple[str, Dict[str, object]]:
    """
    Lê um arquivo .md com front matter e bloco ```prompt.
    Se não houver bloco ```prompt, usa todo o conteúdo como body.
    Retorna (body, meta_dict).
    """
    post = frontmatter.load(str(path))
    content = post.content or ""
    match = _PROMPT_BLOCK_REGEX.search(content)
    body = match.group(1).strip() if match else content.strip()

    # Metadados comuns
    meta: Dict[str, object] = {
        "name": post.get("name", path.stem),
        "description": post.get("description", ""),
        "params": post.get("params", []),
        "format": post.get("format", None),
        "version": post.get("version", 1),
    }
    # Normaliza params
    if not isinstance(meta["params"], list):
        meta["params"] = []
    return body, meta


def _detect_style(body: str, meta_format: Optional[str]) -> str:
    """
    Detecta estilo do template (fstring/jinja) com base no meta e no corpo.
    Prioriza o 'format' do front matter; senão, tenta heurísticas.
    """
    if meta_format in SUPPORTED_STYLES:
        return meta_format

    # Heurística: se contém '{{ ... }}' assume jinja, se contém '{...}' assume fstring
    if re.search(r"\{\{\s*\w+\s*\}\}", body):
        return STYLE_JINJA
    if re.search(r"\{\w+\}", body):
        return STYLE_FSTRING

    # Default seguro: fstring
    return STYLE_FSTRING


def list_templates(exts: Tuple[str, ...] = (".txt", ".md")) -> List[str]:
    """
    Lista nomes (stem) de templates disponíveis no diretório.
    """
    if not TEMPLATES_DIR.exists():
        return []
    names: List[str] = []
    for p in TEMPLATES_DIR.iterdir():
        if p.is_file() and p.suffix in exts:
            names.append(p.stem)
    return sorted(names)


def load_prompt(template_name: str, fallback: Optional[str] = None) -> str:
    """
    Mantém compatibilidade com sua API original:
    - Carrega o conteúdo (body) de um template .txt ou .md
    - Se não existir, retorna fallback (se fornecido) ou lança TemplateNotFound
    """
    path = _resolve_template_path(template_name)

    if not path.exists():
        # Se foi fornecido fallback, logue e retorne
        if fallback is not None:
            logger.warning(
                "Template %s não encontrado, usando fallback. Path: %s",
                template_name,
                path,
            )
            return fallback

        # Caso contrário, descreva templates disponíveis e lance erro
        available = list_templates()
        raise TemplateNotFound(
            f"Template '{template_name}' não encontrado em {path}. "
            f"Disponíveis: {', '.join(available)}"
        )

    try:
        if path.suffix == ".md":
            body, _meta = _read_md(path)
        else:
            body, _meta = _read_txt(path)
        logger.debug("Template %s carregado com sucesso de %s", template_name, path)

        logger.info("📋 Template %s: ", template_name)
        logger.debug("📄 Conteúdo do template (primeiros 200 chars): %s...", body)
        logger.debug("📏 Tamanho total do template: %d caracteres", len(body))
        return body
    except Exception as e:
        if fallback is not None:
            logger.exception("Erro ao carregar template %s, usando fallback: %s", template_name, e)
            return fallback
        logger.exception("Erro ao carregar template %s", template_name)
        raise


def load_prompt_template(template_name: str) -> PromptTemplate:
    """
    Carrega um template completo (com metadados) e detecta o estilo.
    """
    path = _resolve_template_path(template_name)
    if not path.exists():
        available = list_templates()
        raise TemplateNotFound(
            f"Template '{template_name}' não encontrado em {path}. "
            f"Disponíveis: {', '.join(available)}"
        )

    if path.suffix == ".md":
        body, meta = _read_md(path)
    else:
        body, meta = _read_txt(path)
        meta = {
            "name": template_name,
            "description": "",
            "params": [],
            "format": None,
            "version": 1,
        }

    meta_format = meta.get("format")
    fmt = _detect_style(body, meta_format if isinstance(meta_format, str) else None)
    params = meta.get("params", [])
    name = str(meta.get("name", path.stem))

    return PromptTemplate(
        name=name,
        body=body,
        format=fmt,
        params=params if isinstance(params, list) else [],
        source_path=path,
        meta=meta,
    )


def validate_template_variables(
    template: str, expected_vars: List[str], style: str = STYLE_FSTRING
) -> bool:
    """
    Valida se o template contém todas as variáveis esperadas.
    style: 'fstring' para {var}, 'jinja' para {{ var }}
    """
    missing_vars: List[str] = []
    for var in expected_vars:
        if style == STYLE_JINJA:
            # {{ var }} com espaços opcionais
            if re.search(rf"\{{\{{\s*{re.escape(var)}\s*\}}\}}", template) is None:
                missing_vars.append(var)
        else:
            if f"{{{var}}}" not in template:
                missing_vars.append(var)

    if missing_vars:
        logger.warning(
            "Template está faltando variáveis: %s",
            ", ".join(f"{{{v}}}" for v in missing_vars),
        )
        return False
    return True


def render_prompt(tpl: PromptTemplate, variables: Dict[str, object]) -> str:
    """
    Renderiza o template com base no estilo detectado.
    - jinja: usa jinja2 com StrictUndefined (erro se faltar var)
    - fstring: usa format_map (validação já feita antes)
    """
    # Se o template traz params definidos, valide faltantes
    if tpl.params:
        missing = [p for p in tpl.params if p not in variables]
        if missing:
            raise ValueError(
                f"Parâmetros faltando: {missing}. "
                f"Esperados: {tpl.params}. Arquivo: {tpl.source_path}"
            )

    if tpl.format == STYLE_JINJA:
        env = Environment(
            undefined=StrictUndefined,
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        return env.from_string(tpl.body).render(**variables)

    # fstring
    return tpl.body.format_map(variables)


def load_all_prompts(dir_path: Optional[str | Path] = None) -> List[PromptTemplate]:
    """
    Carrega todos os templates .txt e .md do diretório informado ou do TEMPLATES_DIR.
    """
    base = Path(dir_path).resolve() if dir_path else TEMPLATES_DIR
    if not base.exists():
        raise FileNotFoundError(f"Diretório não encontrado: {base}")

    templates: List[PromptTemplate] = []
    for p in base.iterdir():
        if p.is_file() and p.suffix in (".txt", ".md"):
            templates.append(load_prompt_template(p.stem))
    return templates
