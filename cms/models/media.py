"""
Media model for file uploads.

Stores metadata about uploaded files including images, with support for
thumbnails, WebP variants, and organized folder structure.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from ..database import Base


class Media(Base):
    """
    Media/file upload model.

    Stores file metadata including:
    - Original and generated filenames
    - File paths for original, thumbnail, and WebP variants
    - Image dimensions (width/height)
    - SHA256 hash for duplicate detection
    - Accessibility metadata (alt_text, caption)
    """

    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)

    # File information
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255))
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(50))  # MIME type
    file_size = Column(Integer)  # Size in bytes

    # New: Image dimensions
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)

    # New: File hash for duplicate detection
    sha256_hash = Column(String(64), index=True, nullable=True)

    # New: Variant paths
    thumbnail_path = Column(String(500), nullable=True)
    webp_path = Column(String(500), nullable=True)

    # New: Folder organization
    folder_path = Column(String(100), nullable=True)  # e.g., "2024/03"

    # Accessibility metadata
    alt_text = Column(String(500))
    caption = Column(Text)

    # Ownership and timestamps
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    uploader = relationship("User", back_populates="media")

    def __repr__(self) -> str:
        return f"<Media {self.filename}>"

    @property
    def url(self) -> str:
        """
        Get URL for the original media file.

        Returns the public-facing URL path for the uploaded file,
        including folder structure if organized by date.
        """
        if self.folder_path:
            return f"/uploads/{self.folder_path}/{self.filename}"
        return f"/uploads/{self.filename}"

    @property
    def thumbnail_url(self) -> Optional[str]:
        """
        Get URL for the thumbnail version.

        Returns None if no thumbnail has been generated.
        Thumbnails are named with 'thumb_' prefix.
        """
        if not self.thumbnail_path:
            return None

        thumb_name = f"thumb_{self.filename}"
        if self.folder_path:
            return f"/uploads/{self.folder_path}/{thumb_name}"
        return f"/uploads/{thumb_name}"

    @property
    def webp_url(self) -> Optional[str]:
        """
        Get URL for the WebP version.

        Returns None if no WebP variant has been generated.
        WebP files use the same base name with .webp extension.
        """
        if not self.webp_path:
            return None

        # Replace extension with .webp
        base_name = Path(self.filename).stem
        webp_name = f"{base_name}.webp"

        if self.folder_path:
            return f"/uploads/{self.folder_path}/{webp_name}"
        return f"/uploads/{webp_name}"

    @property
    def dimensions(self) -> Optional[str]:
        """
        Get formatted dimensions string.

        Returns dimensions in "WIDTHxHEIGHT" format,
        or None if dimensions are not available.
        """
        if self.width and self.height:
            return f"{self.width}x{self.height}"
        return None

    @property
    def is_image(self) -> bool:
        """Check if this media is an image based on MIME type."""
        if not self.file_type:
            return False
        return self.file_type.startswith("image/")

    @property
    def full_path(self) -> Path:
        """Get the full filesystem path to the original file."""
        return Path(self.file_path)

    @property
    def full_thumbnail_path(self) -> Optional[Path]:
        """Get the full filesystem path to the thumbnail."""
        if self.thumbnail_path:
            return Path(self.thumbnail_path)
        return None

    @property
    def full_webp_path(self) -> Optional[Path]:
        """Get the full filesystem path to the WebP variant."""
        if self.webp_path:
            return Path(self.webp_path)
        return None
