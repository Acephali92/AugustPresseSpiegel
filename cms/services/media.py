"""
Media handling service for file uploads and processing.

Provides comprehensive media management including:
- Secure file validation (extension + magic bytes)
- Image optimization (resize, thumbnail, WebP conversion)
- Duplicate detection via SHA256 hash
- Date-based folder organization
"""

import asyncio
import io
import logging
import mimetypes
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from fastapi import UploadFile, HTTPException, status
from PIL import Image
from sqlalchemy.orm import Session

from ..config import get_settings, Settings
from ..models.media import Media
from ..utils.media import (
    validate_magic_bytes,
    compute_sha256,
    get_image_dimensions,
    generate_secure_filename,
    get_mime_type,
    is_valid_extension,
    sanitize_filename,
)

logger = logging.getLogger(__name__)


@dataclass
class UploadResult:
    """Result of a file upload operation."""
    filename: str
    original_name: str
    file_path: str
    folder_path: str
    file_type: str
    file_size: int
    width: Optional[int] = None
    height: Optional[int] = None
    sha256_hash: Optional[str] = None
    thumbnail_path: Optional[str] = None
    webp_path: Optional[str] = None
    is_duplicate: bool = False
    existing_media: Optional[Media] = None


@dataclass
class ImageInfo:
    """Information about a processed image."""
    width: int
    height: int
    thumbnail_path: Optional[str] = None
    webp_path: Optional[str] = None


class MediaService:
    """
    Service for handling media uploads and processing.

    Provides secure file upload with validation, image processing,
    duplicate detection, and organized file storage.
    """

    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the media service.

        Args:
            settings: Application settings. If None, loads from environment.
        """
        self.settings = settings or get_settings()

    async def validate_upload(
        self,
        file: UploadFile,
        content: bytes
    ) -> Tuple[str, str]:
        """
        Validate an uploaded file for security.

        Performs:
        1. Filename validation
        2. Extension whitelist check
        3. File size check
        4. Magic byte validation

        Args:
            file: The uploaded file object
            content: The raw file content

        Returns:
            Tuple of (extension, mime_type)

        Raises:
            HTTPException: If validation fails
        """
        # Check filename
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Kein Dateiname angegeben"
            )

        # Sanitize and get extension
        sanitized_name = sanitize_filename(file.filename)
        extension = Path(sanitized_name).suffix.lower().lstrip(".")

        # Check extension whitelist
        if not is_valid_extension(extension, self.settings.allowed_extensions):
            allowed = ", ".join(sorted(self.settings.allowed_extensions))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Dateityp nicht erlaubt. Erlaubt: {allowed}"
            )

        # Check file size
        file_size = len(content)
        max_size_mb = self.settings.max_upload_size // (1024 * 1024)
        if file_size > self.settings.max_upload_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Datei zu groß. Maximum: {max_size_mb}MB"
            )

        # Check file is not empty
        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Datei ist leer"
            )

        # Validate magic bytes (security check)
        if not validate_magic_bytes(content, extension):
            logger.warning(
                f"Magic byte validation failed for file: {file.filename}, "
                f"claimed extension: {extension}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Dateiinhalt stimmt nicht mit Dateityp überein"
            )

        # Determine MIME type
        mime_type = get_mime_type(extension)

        logger.info(f"File validated: {file.filename} ({extension}, {file_size} bytes)")

        return extension, mime_type

    async def check_duplicate(
        self,
        sha256_hash: str,
        db: Session
    ) -> Optional[Media]:
        """
        Check if a file with the same hash already exists.

        Args:
            sha256_hash: SHA256 hash of the file content
            db: Database session

        Returns:
            Existing Media object if duplicate found, None otherwise
        """
        if not self.settings.enable_duplicate_detection:
            return None

        existing = db.query(Media).filter(
            Media.sha256_hash == sha256_hash
        ).first()

        if existing:
            logger.info(f"Duplicate detected: {existing.filename} (hash: {sha256_hash[:16]}...)")

        return existing

    async def process_image(
        self,
        content: bytes,
        save_dir: Path,
        filename: str,
        extension: str
    ) -> ImageInfo:
        """
        Process an image: resize if needed, generate thumbnail and WebP.

        Args:
            content: Raw image content
            save_dir: Directory to save processed files
            filename: Base filename for the image
            extension: File extension

        Returns:
            ImageInfo with dimensions and variant paths
        """
        # Run image processing in thread pool to avoid blocking
        return await asyncio.to_thread(
            self._process_image_sync,
            content, save_dir, filename, extension
        )

    def _process_image_sync(
        self,
        content: bytes,
        save_dir: Path,
        filename: str,
        extension: str
    ) -> ImageInfo:
        """Synchronous image processing (runs in thread pool)."""
        thumbnail_path = None
        webp_path = None

        try:
            with Image.open(io.BytesIO(content)) as img:
                width, height = img.size

                # Resize if too large
                if width > self.settings.max_image_width or height > self.settings.max_image_height:
                    img = self._resize_image(img)
                    width, height = img.size

                    # Save resized original
                    original_path = save_dir / filename
                    self._save_image(img, original_path, extension)
                    logger.info(f"Resized image to {width}x{height}")

                # Generate thumbnail
                thumbnail_path = self._generate_thumbnail(
                    img, save_dir, filename
                )

                # Generate WebP version
                if self.settings.convert_to_webp and extension != "webp":
                    webp_path = self._generate_webp(
                        img, save_dir, filename
                    )

                return ImageInfo(
                    width=width,
                    height=height,
                    thumbnail_path=thumbnail_path,
                    webp_path=webp_path
                )

        except Exception as e:
            logger.warning(f"Image processing failed: {e}")
            # Return basic dimensions if we can get them
            dims = get_image_dimensions(content)
            return ImageInfo(
                width=dims[0] if dims else None,
                height=dims[1] if dims else None,
                thumbnail_path=None,
                webp_path=None
            )

    def _resize_image(self, img: Image.Image) -> Image.Image:
        """Resize image to fit within max dimensions."""
        max_w = self.settings.max_image_width
        max_h = self.settings.max_image_height

        # Calculate new size maintaining aspect ratio
        ratio = min(max_w / img.width, max_h / img.height)
        if ratio < 1:
            new_size = (int(img.width * ratio), int(img.height * ratio))
            return img.resize(new_size, Image.Resampling.LANCZOS)
        return img

    def _save_image(self, img: Image.Image, path: Path, extension: str) -> None:
        """Save image with proper format handling."""
        # Convert to RGB for JPEG
        if extension in ("jpg", "jpeg") and img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        img.save(path, quality=self.settings.image_quality, optimize=True)

    def _generate_thumbnail(
        self,
        img: Image.Image,
        save_dir: Path,
        filename: str
    ) -> Optional[str]:
        """Generate thumbnail for an image."""
        try:
            thumb_name = f"thumb_{filename}"
            thumb_path = save_dir / thumb_name

            # Create thumbnail (maintains aspect ratio)
            thumb = img.copy()
            thumb.thumbnail(
                (self.settings.thumbnail_width, self.settings.thumbnail_height),
                Image.Resampling.LANCZOS
            )

            # Convert for JPEG compatibility
            if thumb.mode in ("RGBA", "P", "LA"):
                thumb = thumb.convert("RGB")

            thumb.save(thumb_path, quality=self.settings.image_quality, optimize=True)
            logger.debug(f"Generated thumbnail: {thumb_name}")

            return str(thumb_path)

        except Exception as e:
            logger.warning(f"Thumbnail generation failed: {e}")
            return None

    def _generate_webp(
        self,
        img: Image.Image,
        save_dir: Path,
        filename: str
    ) -> Optional[str]:
        """Generate WebP version of an image."""
        try:
            base_name = Path(filename).stem
            webp_name = f"{base_name}.webp"
            webp_path = save_dir / webp_name

            # Handle transparency
            if img.mode == "P":
                img = img.convert("RGBA")

            img.save(
                webp_path,
                "WEBP",
                quality=self.settings.image_quality,
                optimize=True
            )
            logger.debug(f"Generated WebP: {webp_name}")

            return str(webp_path)

        except Exception as e:
            logger.warning(f"WebP generation failed: {e}")
            return None

    async def save_upload(
        self,
        file: UploadFile,
        user_id: int,
        db: Session,
        alt_text: Optional[str] = None,
        caption: Optional[str] = None
    ) -> UploadResult:
        """
        Process and save an uploaded file.

        This is the main upload pipeline that:
        1. Reads and validates the file
        2. Checks for duplicates
        3. Generates secure filename and folder
        4. Saves the file
        5. Processes images (resize, thumbnail, WebP)
        6. Creates database record

        Args:
            file: The uploaded file
            user_id: ID of the uploading user
            db: Database session
            alt_text: Optional alt text for accessibility
            caption: Optional caption

        Returns:
            UploadResult with file metadata and paths
        """
        # Read file content
        content = await file.read()

        # Validate file
        extension, mime_type = await self.validate_upload(file, content)

        # Compute hash
        sha256_hash = compute_sha256(content)

        # Check for duplicates
        existing = await self.check_duplicate(sha256_hash, db)
        if existing:
            return UploadResult(
                filename=existing.filename,
                original_name=existing.original_name,
                file_path=existing.file_path,
                folder_path=existing.folder_path or "",
                file_type=existing.file_type,
                file_size=existing.file_size,
                width=existing.width,
                height=existing.height,
                sha256_hash=existing.sha256_hash,
                thumbnail_path=existing.thumbnail_path,
                webp_path=existing.webp_path,
                is_duplicate=True,
                existing_media=existing
            )

        # Generate secure filename and folder path
        secure_filename, folder_path, _ = generate_secure_filename(
            file.filename,
            use_date_folder=self.settings.organize_by_date
        )

        # Determine save directory
        if folder_path:
            save_dir = self.settings.uploads_dir / folder_path
        else:
            save_dir = self.settings.uploads_dir

        # Create directory
        save_dir.mkdir(parents=True, exist_ok=True)

        # Save original file
        file_path = save_dir / secure_filename
        await asyncio.to_thread(self._write_file, file_path, content)

        logger.info(f"Saved file: {file_path}")

        # Process image if applicable
        width = None
        height = None
        thumbnail_path = None
        webp_path = None

        if extension in {"png", "jpg", "jpeg", "gif", "webp"}:
            image_info = await self.process_image(
                content, save_dir, secure_filename, extension
            )
            width = image_info.width
            height = image_info.height
            thumbnail_path = image_info.thumbnail_path
            webp_path = image_info.webp_path

        return UploadResult(
            filename=secure_filename,
            original_name=sanitize_filename(file.filename),
            file_path=str(file_path),
            folder_path=folder_path,
            file_type=mime_type,
            file_size=len(content),
            width=width,
            height=height,
            sha256_hash=sha256_hash,
            thumbnail_path=thumbnail_path,
            webp_path=webp_path,
            is_duplicate=False,
            existing_media=None
        )

    def _write_file(self, path: Path, content: bytes) -> None:
        """Write content to file (synchronous, runs in thread pool)."""
        with open(path, "wb") as f:
            f.write(content)

    async def delete_media_files(self, media: Media) -> bool:
        """
        Delete all files associated with a media record.

        Deletes original file, thumbnail, and WebP variant.

        Args:
            media: The media record to delete files for

        Returns:
            True if any files were deleted, False otherwise
        """
        deleted = False

        # Delete original
        if media.file_path:
            original_path = Path(media.file_path)
            if original_path.exists():
                await asyncio.to_thread(os.remove, original_path)
                logger.info(f"Deleted original: {original_path}")
                deleted = True

        # Delete thumbnail
        if media.thumbnail_path:
            thumb_path = Path(media.thumbnail_path)
            if thumb_path.exists():
                await asyncio.to_thread(os.remove, thumb_path)
                logger.info(f"Deleted thumbnail: {thumb_path}")
                deleted = True

        # Delete WebP
        if media.webp_path:
            webp_path = Path(media.webp_path)
            if webp_path.exists():
                await asyncio.to_thread(os.remove, webp_path)
                logger.info(f"Deleted WebP: {webp_path}")
                deleted = True

        return deleted


# Module-level instance for convenience
_media_service: Optional[MediaService] = None


def get_media_service() -> MediaService:
    """Get or create the media service instance."""
    global _media_service
    if _media_service is None:
        _media_service = MediaService()
    return _media_service


# Legacy function wrappers for backwards compatibility

def get_file_extension(filename: str) -> str:
    """Get file extension from filename."""
    return Path(filename).suffix.lower().lstrip(".")


async def save_upload(file: UploadFile) -> dict:
    """
    Legacy wrapper for save_upload.

    Note: This doesn't create a database record or check duplicates.
    Use MediaService.save_upload() for full functionality.
    """
    service = get_media_service()
    content = await file.read()
    extension, mime_type = await service.validate_upload(file, content)

    # Reset file position
    await file.seek(0)

    # Generate filename
    secure_filename, folder_path, _ = generate_secure_filename(
        file.filename,
        use_date_folder=service.settings.organize_by_date
    )

    # Save file
    if folder_path:
        save_dir = service.settings.uploads_dir / folder_path
    else:
        save_dir = service.settings.uploads_dir

    save_dir.mkdir(parents=True, exist_ok=True)
    file_path = save_dir / secure_filename

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    return {
        "filename": secure_filename,
        "original_name": file.filename,
        "file_path": str(file_path),
        "file_type": mime_type,
        "file_size": len(content),
        "folder_path": folder_path,
    }


def delete_file(filename: str, folder_path: Optional[str] = None) -> bool:
    """Delete a file from uploads directory."""
    settings = get_settings()

    if folder_path:
        file_path = settings.uploads_dir / folder_path / filename
    else:
        file_path = settings.uploads_dir / filename

    if file_path.exists():
        os.remove(file_path)
        return True
    return False


def get_file_path(filename: str, folder_path: Optional[str] = None) -> Optional[Path]:
    """Get full path for a file."""
    settings = get_settings()

    if folder_path:
        file_path = settings.uploads_dir / folder_path / filename
    else:
        file_path = settings.uploads_dir / filename

    if file_path.exists():
        return file_path
    return None
