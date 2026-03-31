"""
Article management routes with role-based permissions.
"""

from datetime import datetime
from typing import Optional
from math import ceil

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..database import get_db
from ..models.user import User
from ..models.article import Article, AnalysisModule, ArticleStatus
from ..schemas.article import (
    ArticleCreate,
    ArticleUpdate,
    ArticleResponse,
    ArticleList,
    AnalysisModuleCreate,
    AnalysisModuleUpdate,
    AnalysisModuleResponse,
)
from ..services.auth import get_current_user, get_current_admin, log_action
from ..utils.slugify import generate_slug

router = APIRouter()


def check_article_access(article: Article, user: User, require_owner: bool = False):
    """Check if user can access/modify an article."""
    if user.is_admin:
        return True
    if require_owner and article.author_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only modify your own articles"
        )
    if article.author_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own articles"
        )
    return True


@router.get("/", response_model=ArticleList)
async def list_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[ArticleStatus] = None,
    category: Optional[str] = None,
    featured: Optional[bool] = None,
    author_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List articles with filtering and pagination."""
    query = db.query(Article)

    # Non-admins can only see their own articles
    if not current_user.is_admin:
        query = query.filter(Article.author_id == current_user.id)
    elif author_id:
        query = query.filter(Article.author_id == author_id)

    # Apply filters
    if status_filter:
        query = query.filter(Article.status == status_filter)
    if category:
        query = query.filter(Article.category == category)
    if featured is not None:
        query = query.filter(Article.featured == featured)

    # Get total count
    total = query.count()
    pages = ceil(total / page_size)

    # Apply pagination
    articles = (
        query
        .order_by(desc(Article.updated_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ArticleList(
        items=articles,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.post("/", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
async def create_article(
    request: Request,
    article_data: ArticleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new article."""
    # Generate slug if not provided
    slug = article_data.slug or generate_slug(article_data.title)

    # Ensure slug is unique
    base_slug = slug
    counter = 1
    while db.query(Article).filter(Article.slug == slug).first():
        slug = f"{base_slug}-{counter}"
        counter += 1

    article = Article(
        slug=slug,
        title=article_data.title,
        kicker=article_data.kicker,
        deck=article_data.deck,
        lead_paragraph=article_data.lead_paragraph,
        body=article_data.body,
        author_id=current_user.id,
        category=article_data.category,
        tags=article_data.tags,
        meta_description=article_data.meta_description,
        featured=article_data.featured,
        featured_position=article_data.featured_position,
    )

    db.add(article)
    db.commit()
    db.refresh(article)

    log_action(
        db,
        action="create_article",
        user=current_user,
        entity_type="article",
        entity_id=article.id,
        details=f"Created article: {article.title}",
        ip_address=request.client.host if request.client else None,
    )

    return article


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user)
    return article


@router.put("/{article_id}", response_model=ArticleResponse)
async def update_article(
    article_id: int,
    request: Request,
    article_update: ArticleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user, require_owner=True)

    update_data = article_update.model_dump(exclude_unset=True)

    # Authors cannot change status (only admins can publish)
    if not current_user.is_admin and "status" in update_data:
        del update_data["status"]

    # Check slug uniqueness if changing
    if "slug" in update_data and update_data["slug"] != article.slug:
        if db.query(Article).filter(Article.slug == update_data["slug"]).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug already exists"
            )

    for field, value in update_data.items():
        setattr(article, field, value)

    db.commit()
    db.refresh(article)

    log_action(
        db,
        action="update_article",
        user=current_user,
        entity_type="article",
        entity_id=article.id,
        details=f"Updated article: {article.title}",
        ip_address=request.client.host if request.client else None,
    )

    return article


@router.delete("/{article_id}")
async def delete_article(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user, require_owner=True)

    title = article.title
    db.delete(article)
    db.commit()

    log_action(
        db,
        action="delete_article",
        user=current_user,
        entity_type="article",
        entity_id=article_id,
        details=f"Deleted article: {title}",
        ip_address=request.client.host if request.client else None,
    )

    return {"message": f"Article '{title}' deleted"}


@router.post("/{article_id}/publish", response_model=ArticleResponse)
async def publish_article(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Publish an article (admin only)."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    article.status = ArticleStatus.PUBLISHED
    article.published_at = datetime.utcnow()
    db.commit()
    db.refresh(article)

    log_action(
        db,
        action="publish_article",
        user=current_admin,
        entity_type="article",
        entity_id=article.id,
        details=f"Published article: {article.title}",
        ip_address=request.client.host if request.client else None,
    )

    return article


@router.post("/{article_id}/unpublish", response_model=ArticleResponse)
async def unpublish_article(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Unpublish an article (admin only)."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    article.status = ArticleStatus.DRAFT
    db.commit()
    db.refresh(article)

    log_action(
        db,
        action="unpublish_article",
        user=current_admin,
        entity_type="article",
        entity_id=article.id,
        details=f"Unpublished article: {article.title}",
        ip_address=request.client.host if request.client else None,
    )

    return article


# Analysis module routes
@router.post("/{article_id}/modules", response_model=AnalysisModuleResponse, status_code=status.HTTP_201_CREATED)
async def add_module(
    article_id: int,
    module_data: AnalysisModuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add an analysis module to an article."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user, require_owner=True)

    module = AnalysisModule(
        article_id=article_id,
        module_type=module_data.module_type,
        header=module_data.header,
        title=module_data.title,
        content=module_data.content,
        position=module_data.position,
    )

    db.add(module)
    db.commit()
    db.refresh(module)

    return module


@router.put("/{article_id}/modules/{module_id}", response_model=AnalysisModuleResponse)
async def update_module(
    article_id: int,
    module_id: int,
    module_update: AnalysisModuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an analysis module."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user, require_owner=True)

    module = db.query(AnalysisModule).filter(
        AnalysisModule.id == module_id,
        AnalysisModule.article_id == article_id
    ).first()

    if not module:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Module not found"
        )

    update_data = module_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(module, field, value)

    db.commit()
    db.refresh(module)

    return module


@router.delete("/{article_id}/modules/{module_id}")
async def delete_module(
    article_id: int,
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an analysis module."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    check_article_access(article, current_user, require_owner=True)

    module = db.query(AnalysisModule).filter(
        AnalysisModule.id == module_id,
        AnalysisModule.article_id == article_id
    ).first()

    if not module:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Module not found"
        )

    db.delete(module)
    db.commit()

    return {"message": "Module deleted"}
