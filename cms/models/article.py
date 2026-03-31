"""
Article-related models: Article, AnalysisModule.
"""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, JSON
)
from sqlalchemy.orm import relationship

from ..database import Base


class ArticleStatus(str, PyEnum):
    """Article publication status."""
    DRAFT = "draft"
    REVIEW = "review"
    PUBLISHED = "published"


class ModuleType(str, PyEnum):
    """Analysis module types."""
    ANALYSIS = "analysis"
    TELEGRAM = "telegram"
    SOURCES = "sources"


class Article(Base):
    """Article/post model."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    kicker = Column(String(200))  # e.g., "Medienanalyse"
    deck = Column(String(500))  # Subtitle/summary
    lead_paragraph = Column(Text)  # Opening paragraph (lead)
    body = Column(Text, nullable=False)  # Main content in Markdown

    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(ArticleStatus), default=ArticleStatus.DRAFT, nullable=False)

    # Front page features
    featured = Column(Boolean, default=False)
    featured_position = Column(Integer)  # Grid position 1-6

    # Categorization
    category = Column(String(100))
    tags = Column(JSON, default=list)  # List of tags

    # SEO
    meta_description = Column(String(300))

    # Timestamps
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    author = relationship("User", back_populates="articles")
    modules = relationship(
        "AnalysisModule",
        back_populates="article",
        cascade="all, delete-orphan",
        order_by="AnalysisModule.position"
    )

    def __repr__(self):
        return f"<Article {self.slug}>"


class AnalysisModule(Base):
    """Sidebar analysis modules (telegram box, analysis box, sources)."""

    __tablename__ = "article_analysis_modules"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(
        Integer,
        ForeignKey("articles.id", ondelete="CASCADE"),
        nullable=False
    )
    module_type = Column(Enum(ModuleType), nullable=False)
    header = Column(String(100))  # e.g., "Im Klartext"
    title = Column(String(200))  # Module title
    content = Column(Text)  # Module content (can be Markdown)
    position = Column(Integer, default=0)  # Order in sidebar

    # Relationships
    article = relationship("Article", back_populates="modules")

    def __repr__(self):
        return f"<AnalysisModule {self.module_type} for article {self.article_id}>"
