"""
Media handling service for file uploads and processing.
"""

import os
import uuid
import mimetypes
from pathlib import Path
from typing import Optional

from fastapi import UploadFile, HTTPException, status
from PIL import Image

from ..config import get_settings

settings = get_settings()


def get_file_extension(filename: str) -> str:
    """Get file extension from filename."""
    return Path(filename).suffix.lower().lstrip(".")


def validate_file(file: UploadFile) -> tuple[str, str]:
    """
    Validate uploaded file.
    Returns (extension, mime_type) if valid.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided"
        )

    extension = get_file_extension(file.filename)
    if extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {', '.join(settings.allowed_extensions)}"
        )

    # Get MIME type
    mime_type = file.content_type or mimetypes.guess_type(file.filename)[0] or "application/octet-stream"

    return extension, mime_type


def generate_unique_filename(original_filename: str) -> str:
    """Generate a unique filename to prevent collisions."""
    extension = get_file_extension(original_filename)
    unique_id = uuid.uuid4().hex[:12]
    return f"{unique_id}.{extension}"


async def save_upload(file: UploadFile) -> dict:
    """
    Save an uploaded file to the uploads directory.
    Returns file metadata.
    """
    # Validate file
    extension, mime_type = validate_file(file)

    # Generate unique filename
    unique_filename = generate_unique_filename(file.filename)
    file_path = settings.uploads_dir / unique_filename

    # Ensure uploads directory exists
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)

    # Read file content
    content = await file.read()

    # Check file size
    file_size = len(content)
    if file_size > settings.max_upload_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.max_upload_size // (1024*1024)}MB"
        )

    # Save file
    with open(file_path, "wb") as f:
        f.write(content)

    # Process image if applicable
    if extension in {"png", "jpg", "jpeg", "gif", "webp"}:
        try:
            process_image(file_path)
        except Exception:
            pass  # Non-critical, continue even if processing fails

    return {
        "filename": unique_filename,
        "original_name": file.filename,
        "file_path": str(file_path),
        "file_type": mime_type,
        "file_size": file_size,
    }


def process_image(file_path: Path, max_width: int = 2000, quality: int = 85):
    """
    Process an image: resize if too large, optimize.
    """
    with Image.open(file_path) as img:
        # Convert RGBA to RGB for JPEG
        if img.mode in ("RGBA", "P") and file_path.suffix.lower() in (".jpg", ".jpeg"):
            img = img.convert("RGB")

        # Resize if too wide
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        # Save with optimization
        img.save(file_path, optimize=True, quality=quality)


def delete_file(filename: str) -> bool:
    """Delete a file from uploads directory."""
    file_path = settings.uploads_dir / filename
    if file_path.exists():
        os.remove(file_path)
        return True
    return False


def get_file_path(filename: str) -> Optional[Path]:
    """Get full path for a file."""
    file_path = settings.uploads_dir / filename
    if file_path.exists():
        return file_path
    return None
