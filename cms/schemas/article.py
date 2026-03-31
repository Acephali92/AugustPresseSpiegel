"""
Article-related Pydantic schemas.
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field

from ..models.article import ArticleStatus, ModuleType


class AnalysisModuleBase(BaseModel):
    """Base analysis module schema."""
    module_type: ModuleType
    header: Optional[str] = Field(None, max_length=100)
    title: Optional[str] = Field(None, max_length=200)
    content: Optional[str] = None
    position: int = 0


class AnalysisModuleCreate(AnalysisModuleBase):
    """Schema for creating an analysis module."""
    pass


class AnalysisModuleUpdate(BaseModel):
    """Schema for updating an analysis module."""
    module_type: Optional[ModuleType] = None
    header: Optional[str] = Field(None, max_length=100)
    title: Optional[str] = Field(None, max_length=200)
    content: Optional[str] = None
    position: Optional[int] = None


class AnalysisModuleResponse(AnalysisModuleBase):
    """Analysis module response schema."""
    id: int
    article_id: int

    class Config:
        from_attributes = True


class ArticleBase(BaseModel):
    """Base article schema."""
    title: str = Field(..., max_length=500)
    kicker: Optional[str] = Field(None, max_length=200)
    deck: Optional[str] = Field(None, max_length=500)
    lead_paragraph: Optional[str] = None
    body: str
    category: Optional[str] = Field(None, max_length=100)
    tags: List[str] = []
    meta_description: Optional[str] = Field(None, max_length=300)


class ArticleCreate(ArticleBase):
    """Schema for creating an article."""
    slug: Optional[str] = Field(None, max_length=255)
    featured: bool = False
    featured_position: Optional[int] = Field(None, ge=1, le=6)


class ArticleUpdate(BaseModel):
    """Schema for updating an article."""
    title: Optional[str] = Field(None, max_length=500)
    slug: Optional[str] = Field(None, max_length=255)
    kicker: Optional[str] = Field(None, max_length=200)
    deck: Optional[str] = Field(None, max_length=500)
    lead_paragraph: Optional[str] = None
    body: Optional[str] = None
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    meta_description: Optional[str] = Field(None, max_length=300)
    status: Optional[ArticleStatus] = None
    featured: Optional[bool] = None
    featured_position: Optional[int] = Field(None, ge=1, le=6)


class AuthorResponse(BaseModel):
    """Minimal author info for article response."""
    id: int
    username: str
    display_name: Optional[str]

    class Config:
        from_attributes = True


class ArticleResponse(ArticleBase):
    """Article response schema."""
    id: int
    slug: str
    author_id: int
    author: AuthorResponse
    status: ArticleStatus
    featured: bool
    featured_position: Optional[int]
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    modules: List[AnalysisModuleResponse] = []

    class Config:
        from_attributes = True


class ArticleList(BaseModel):
    """Article list response with pagination."""
    items: List[ArticleResponse]
    total: int
    page: int
    page_size: int
    pages: int
