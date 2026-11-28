"""
Media utility functions for file validation and processing.

This module provides security utilities for validating uploaded files,
including magic byte validation, SHA256 hashing, and image dimension extraction.
"""

import hashlib
import io
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image

# Magic byte signatures for supported file types
# These are the file headers that identify the actual file format
MAGIC_BYTES: dict[str, list[bytes]] = {
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "gif": [b"GIF87a", b"GIF89a"],
    "webp": [b"RIFF"],  # WebP files start with RIFF, followed by file size, then WEBP
    "svg": [
        b"<?xml",
        b"<svg",
        b"\xef\xbb\xbf<?xml",  # UTF-8 BOM + <?xml
        b"\xef\xbb\xbf<svg",   # UTF-8 BOM + <svg
    ],
}

# Additional check for WebP: after RIFF header, bytes 8-12 should be "WEBP"
WEBP_SIGNATURE = b"WEBP"
WEBP_SIGNATURE_OFFSET = 8

# MIME type mapping
EXTENSION_TO_MIME: dict[str, str] = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
    "svg": "image/svg+xml",
}


def validate_magic_bytes(content: bytes, extension: str) -> bool:
    """
    Validate that file content matches expected magic bytes for the given extension.

    This prevents attackers from uploading malicious files with fake extensions.
    For example, uploading an executable renamed to .jpg would fail this check.

    Args:
        content: The raw file content (at least first 16 bytes needed)
        extension: The file extension (without dot), e.g., "jpg", "png"

    Returns:
        True if the content matches the expected magic bytes, False otherwise

    Examples:
        >>> with open("image.jpg", "rb") as f:
        ...     content = f.read()
        >>> validate_magic_bytes(content, "jpg")
        True
    """
    extension = extension.lower().strip(".")

    if extension not in MAGIC_BYTES:
        return False

    signatures = MAGIC_BYTES[extension]

    # Check if content starts with any of the valid signatures
    for signature in signatures:
        if content.startswith(signature):
            # Special case for WebP: verify WEBP marker at offset 8
            if extension == "webp":
                if len(content) >= 12:
                    webp_marker = content[WEBP_SIGNATURE_OFFSET:WEBP_SIGNATURE_OFFSET + 4]
                    return webp_marker == WEBP_SIGNATURE
                return False
            return True

    return False


def compute_sha256(content: bytes) -> str:
    """
    Compute SHA256 hash of file content.

    Used for duplicate detection and file integrity verification.

    Args:
        content: The raw file content

    Returns:
        Hexadecimal string representation of the SHA256 hash (64 characters)

    Examples:
        >>> compute_sha256(b"Hello, World!")
        'dffd6021bb2bd5b0af676290809ec3a53191dd81c7f70a4b28688a362182986f'
    """
    return hashlib.sha256(content).hexdigest()


def get_image_dimensions(content: bytes) -> Optional[Tuple[int, int]]:
    """
    Extract image dimensions from file content.

    Uses PIL to read image metadata without fully loading the image into memory.
    Returns None for non-image files or if dimensions cannot be determined.

    Args:
        content: The raw file content

    Returns:
        Tuple of (width, height) in pixels, or None if not an image

    Examples:
        >>> with open("photo.jpg", "rb") as f:
        ...     dims = get_image_dimensions(f.read())
        >>> print(dims)
        (1920, 1080)
    """
    try:
        with Image.open(io.BytesIO(content)) as img:
            return img.size  # Returns (width, height)
    except Exception:
        # Not a valid image or unsupported format
        return None


def generate_secure_filename(
    original_name: str,
    use_date_folder: bool = True
) -> Tuple[str, str, str]:
    """
    Generate a secure, unique filename with optional date-based folder path.

    Creates a filename using UUID and timestamp to prevent:
    - Filename collisions
    - Path traversal attacks
    - Overwriting existing files

    Args:
        original_name: The original filename (used to extract extension)
        use_date_folder: If True, returns a YYYY/MM folder path

    Returns:
        Tuple of (secure_filename, folder_path, extension)
        - secure_filename: UUID-based filename with original extension
        - folder_path: YYYY/MM format folder path (empty string if use_date_folder=False)
        - extension: The lowercase file extension without dot

    Examples:
        >>> generate_secure_filename("My Photo.JPG")
        ('a1b2c3d4e5f6_1711900800.jpg', '2024/03', 'jpg')

        >>> generate_secure_filename("document.pdf", use_date_folder=False)
        ('f6e5d4c3b2a1_1711900800.pdf', '', 'pdf')
    """
    # Extract and normalize extension
    path = Path(original_name)
    extension = path.suffix.lower().strip(".")

    # Generate unique identifier
    unique_id = uuid.uuid4().hex[:12]
    timestamp = int(datetime.utcnow().timestamp())

    # Create secure filename
    secure_name = f"{unique_id}_{timestamp}.{extension}"

    # Generate folder path
    folder_path = ""
    if use_date_folder:
        now = datetime.utcnow()
        folder_path = f"{now.year}/{now.month:02d}"

    return secure_name, folder_path, extension


def get_mime_type(extension: str) -> str:
    """
    Get MIME type for a given file extension.

    Args:
        extension: File extension without dot (e.g., "jpg", "png")

    Returns:
        MIME type string, or "application/octet-stream" if unknown

    Examples:
        >>> get_mime_type("jpg")
        'image/jpeg'
        >>> get_mime_type("png")
        'image/png'
    """
    extension = extension.lower().strip(".")
    return EXTENSION_TO_MIME.get(extension, "application/octet-stream")


def is_valid_extension(extension: str, allowed: set[str]) -> bool:
    """
    Check if file extension is in the allowed set.

    Args:
        extension: File extension to check (with or without dot)
        allowed: Set of allowed extensions (without dots)

    Returns:
        True if extension is allowed, False otherwise
    """
    extension = extension.lower().strip(".")
    return extension in allowed


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in bytes to human-readable string.

    Args:
        size_bytes: File size in bytes

    Returns:
        Human-readable size string (e.g., "1.5 MB", "256 KB")
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}" if unit != "B" else f"{size_bytes} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing potentially dangerous characters.

    Removes path separators, null bytes, and other dangerous characters
    while preserving the basic filename structure.

    Args:
        filename: The original filename to sanitize

    Returns:
        Sanitized filename safe for use in file paths
    """
    # Remove path separators and dangerous characters
    dangerous_chars = ['/', '\\', '\x00', '..', '<', '>', ':', '"', '|', '?', '*']

    sanitized = filename
    for char in dangerous_chars:
        sanitized = sanitized.replace(char, '_')

    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')

    # Ensure we have a valid filename
    if not sanitized:
        sanitized = "unnamed"

    return sanitized
