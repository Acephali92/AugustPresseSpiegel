"""
Media-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class MediaBase(BaseModel):
    """Base media schema."""
    alt_text: Optional[str] = Field(None, max_length=500)
    caption: Optional[str] = None


class MediaCreate(MediaBase):
    """Schema for creating media (metadata only, file handled separately)."""
    filename: str
    original_name: str
    file_path: str
    file_type: str
    file_size: int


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
    """Media response schema."""
    id: int
    filename: str
    original_name: Optional[str]
    file_type: Optional[str]
    file_size: Optional[int]
    url: str
    uploaded_by: Optional[int]
    uploader: Optional[UploaderResponse]
    created_at: datetime

    class Config:
        from_attributes = True


class MediaList(BaseModel):
    """Media list response with pagination."""
    items: list[MediaResponse]
    total: int
    page: int
    page_size: int
    pages: int
