# File: backend/src/common/validators/file_validator.py
"""
Validação de arquivos para upload.

Implementa validações de segurança e qualidade para arquivos enviados,
seguindo as melhores práticas do FastAPI.
"""

import logging
import mimetypes
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from src.core.errors import BusinessLogicError

logger = logging.getLogger(__name__)

# ======================================================
# 📏 Configurações de Validação
# ======================================================

MAX_FILE_SIZE = 300 * 1024 * 1024  # 300MB em bytes
ALLOWED_MIME_TYPES = {
    "audio/mpeg",  # MP3
    "audio/mp3",  # MP3 (alias)
    "audio/wav",  # WAV
    "audio/x-wav",  # WAV (alias)
    "video/mp4",  # MP4 (pode conter áudio)
    "audio/mp4",  # MP4 (formato áudio)
}
ALLOWED_EXTENSIONS = {".mp3", ".wav", ".mp4"}


# ======================================================
# ✅ Função de Validação
# ======================================================


async def validate_audio_file(file: UploadFile) -> None:
    """
    Valida arquivo de áudio antes do upload.

    Args:
        file: Arquivo enviado pelo cliente

    Raises:
        HTTPException: Se o arquivo for inválido (400 Bad Request)

    Validações:
        1. Nome do arquivo presente
        2. Extensão permitida (.mp3, .wav, .mp4)
        3. MIME type permitido
        4. Tamanho dentro do limite (300MB)

    Example:
        ```python
        @router.post("/upload/")
        async def upload(file: UploadFile = File(...)):
            await validate_audio_file(file)  # ✅ Validação automática
            # Continuar com upload...
        ```
    """

    # 1️⃣ Validar nome do arquivo
    if not file.filename:
        logger.warning("❌ Upload sem nome de arquivo")
        raise BusinessLogicError(
            detail={
                "message": "Arquivo Inválido",
                "description": "O arquivo enviado não possui um nome válido",
            }
        )

    # 2️⃣ Validar extensão
    file_path = Path(file.filename)
    extension = file_path.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        logger.warning(f"❌ Extensão não permitida: {extension} (arquivo: {file.filename})")
        raise BusinessLogicError(
            detail={
                "message": "Formato Não Suportado",
                "description": f"Extensão '{extension}' não é permitida. Use: {', '.join(ALLOWED_EXTENSIONS)}",
            }
        )

    # 3️⃣ Validar MIME type
    # Pega MIME type do cliente (mais confiável que adivinhar pela extensão)
    content_type = file.content_type

    # Se não vier do cliente, tenta inferir pela extensão
    if not content_type:
        content_type, _ = mimetypes.guess_type(file.filename)

    if content_type not in ALLOWED_MIME_TYPES:
        logger.warning(f"❌ MIME type não permitido: {content_type} (arquivo: {file.filename})")
        raise BusinessLogicError(
            detail={
                "message": "Tipo de Arquivo Inválido",
                "description": f"'{content_type}' não é suportado. Envie arquivos MP3, WAV ou MP4",
            }
        )

    # 4️⃣ Validar tamanho do arquivo
    # Nota: file.size pode ser None dependendo do cliente
    # Precisamos ler o arquivo para ter certeza
    file.file.seek(0, 2)  # Vai para o final do arquivo
    file_size = file.file.tell()  # Pega a posição (= tamanho)
    file.file.seek(0)  # Volta para o início

    if file_size > MAX_FILE_SIZE:
        size_mb = file_size / (1024 * 1024)
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        logger.warning(f"❌ Arquivo muito grande: {size_mb:.2f}MB (máximo: {max_mb:.0f}MB)")
        raise BusinessLogicError(
            detail={
                "message": "Arquivo Muito Grande",
                "description": f"Tamanho: {size_mb:.1f}MB. Máximo permitido: {max_mb:.0f}MB",
            }
        )

    # ✅ Arquivo válido
    logger.info(
        f"✅ Arquivo validado: {file.filename} "
        f"({file_size / (1024 * 1024):.2f}MB, {content_type})"
    )


# ======================================================
# 📊 Função Auxiliar - Info do Arquivo
# ======================================================


def format_file_size(size_bytes: float) -> str:
    """
    Formata tamanho de arquivo em formato legível.

    Args:
        size_bytes: Tamanho em bytes

    Returns:
        String formatada (ex: "15.3 MB", "2.1 GB")
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
