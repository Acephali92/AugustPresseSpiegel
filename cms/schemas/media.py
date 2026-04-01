"""
Media-related Pydantic schemas.

Includes schemas for media upload, response, search/filter, and batch operations.
"""

from datetime import datetime, date
from typing import Optional, List
from enum import Enum

from pydantic import BaseModel, Field


class SortOrder(str, Enum):
    """Sort order enumeration."""
    ASC = "asc"
    DESC = "desc"


class MediaSortField(str, Enum):
    """Fields available for sorting media."""
    CREATED_AT = "created_at"
    FILE_SIZE = "file_size"
    ORIGINAL_NAME = "original_name"


class MediaBase(BaseModel):
    """Base media schema with accessibility fields."""
    alt_text: Optional[str] = Field(None, max_length=500, description="Alt text for accessibility")
    caption: Optional[str] = Field(None, description="Image caption or description")


class MediaCreate(MediaBase):
    """
    Schema for creating media record (metadata only).

    The actual file is handled separately via multipart upload.
    """
    filename: str
    original_name: str
    file_path: str
    file_type: str
    file_size: int
    folder_path: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    sha256_hash: Optional[str] = None
    thumbnail_path: Optional[str] = None
    webp_path: Optional[str] = None


class MediaUpdate(BaseModel):
    """Schema for updating media metadata."""
    alt_text: Optional[str] = Field(None, max_length=500)
    caption: Optional[str] = None


class UploaderResponse(BaseModel):
    """Minimal uploader info for media response."""
    id: int
    username: str

    class Config:
        from_attributes = True


class MediaResponse(MediaBase):
    """
    Full media response schema.

    Includes all metadata and computed URLs for original,
    thumbnail, and WebP variants.
    """
    id: int
    filename: str
    original_name: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None

    # URLs
    url: str
    thumbnail_url: Optional[str] = None
    webp_url: Optional[str] = None

    # Dimensions
    width: Optional[int] = None
    height: Optional[int] = None

    # Organization
    folder_path: Optional[str] = None

    # Ownership
    uploaded_by: Optional[int] = None
    uploader: Optional[UploaderResponse] = None

    # Timestamp
    created_at: datetime

    class Config:
        from_attributes = True


class MediaUploadResponse(BaseModel):
    """
    Response for single file upload.

    Includes the uploaded media, markdown syntax for embedding,
    and any processing warnings.
    """
    media: MediaResponse
    is_duplicate: bool = False
    warnings: List[str] = Field(default_factory=list)
    markdown: str = Field(..., description="Markdown syntax for embedding the image")


class UploadError(BaseModel):
    """Error detail for a failed upload."""
    filename: str
    error: str


class MultiUploadResponse(BaseModel):
    """
    Response for batch file upload.

    Reports successful uploads and any failures separately.
    """
    uploaded: List[MediaResponse]
    failed: List[UploadError]
    total_uploaded: int
    total_failed: int


class DuplicateCheckResponse(BaseModel):
    """Response for duplicate check endpoint."""
    is_duplicate: bool
    existing_media: Optional[MediaResponse] = None


class MediaSearchParams(BaseModel):
    """
    Search and filter parameters for media listing.

    All parameters are optional and can be combined.
    """
    search: Optional[str] = Field(
        None,
        description="Search in filename, alt_text, and caption"
    )
    file_type: Optional[str] = Field(
        None,
        description="Filter by MIME type (e.g., 'image/jpeg')"
    )
    date_from: Optional[date] = Field(
        None,
        description="Filter by upload date (from)"
    )
    date_to: Optional[date] = Field(
        None,
        description="Filter by upload date (to)"
    )
    uploaded_by: Optional[int] = Field(
        None,
        description="Filter by uploader ID"
    )
    sort_by: MediaSortField = Field(
        MediaSortField.CREATED_AT,
        description="Field to sort by"
    )
    sort_order: SortOrder = Field(
        SortOrder.DESC,
        description="Sort order (asc or desc)"
    )


class MediaList(BaseModel):
    """Media list response with pagination."""
    items: List[MediaResponse]
    total: int
    page: int
    page_size: int
    pages: int


class MediaStats(BaseModel):
    """Statistics about media library."""
    total_files: int
    total_size: int
    total_images: int
    by_type: dict[str, int]
