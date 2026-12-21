"""Secure file upload validation and storage helpers."""

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import ValidationError


async def validate_and_save_pdf(upload: UploadFile, subfolder: str) -> tuple[str, Path, bytes]:
    """Validate an uploaded PDF (extension, magic bytes, size) and save safely."""
    settings = get_settings()
    original_name = Path(upload.filename or "document.pdf").name
    if not original_name.lower().endswith(".pdf"):
        raise ValidationError("Only PDF (.pdf) files are allowed.")

    content = await upload.read()
    if not content:
        raise ValidationError("Uploaded PDF file is empty.")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValidationError(f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.")

    if not content.lstrip().startswith(b"%PDF-"):
        raise ValidationError("Invalid PDF file signature. Please upload a genuine PDF document.")

    target_dir = settings.upload_path / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_filename = f"{uuid4().hex}_{original_name}"
    target_path = target_dir / safe_filename
    target_path.write_bytes(content)

    return original_name, target_path, content
