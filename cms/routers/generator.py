"""
Static site generator routes (admin only).
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.user import User
from ..models.article import Article, ArticleStatus
from ..services.auth import get_current_user, get_current_admin, log_action
from ..services.generator import SiteGenerator

router = APIRouter()


@router.post("/build")
async def build_site(
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Build the entire static site (admin only)."""
    generator = SiteGenerator(db)
    results = generator.build_all()

    log_action(
        db,
        action="build_site",
        user=current_admin,
        details=f"Built {results['articles']} articles, {len(results['pages'])} pages",
        ip_address=request.client.host if request.client else None,
    )

    return {
        "status": "success" if not results["errors"] else "partial",
        "articles_built": results["articles"],
        "pages_built": results["pages"],
        "errors": results["errors"] if results["errors"] else None,
    }


@router.post("/build/{article_id}")
async def build_article(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Build a single article (admin only)."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    if article.status != ArticleStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Article must be published to build"
        )

    generator = SiteGenerator(db)
    output_path = generator.build_single_article(article_id)

    if not output_path:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to build article"
        )

    log_action(
        db,
        action="build_article",
        user=current_admin,
        entity_type="article",
        entity_id=article_id,
        details=f"Built article: {article.title}",
        ip_address=request.client.host if request.client else None,
    )

    return {
        "status": "success",
        "article": article.title,
        "output_path": output_path,
    }


@router.get("/preview/{article_id}")
async def preview_article(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Preview an article as HTML (any authenticated user)."""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )

    # Check access
    if not current_user.is_admin and article.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    generator = SiteGenerator(db)
    html = generator.build_article(article)

    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html)


@router.get("/status")
async def get_build_status(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Get build status and statistics (admin only)."""
    from ..config import get_settings
    settings = get_settings()

    # Count articles
    total_articles = db.query(Article).count()
    published_articles = db.query(Article).filter(
        Article.status == ArticleStatus.PUBLISHED
    ).count()

    # Check public directory
    public_exists = settings.public_dir.exists()
    article_files = 0
    if public_exists:
        article_dir = settings.public_dir / "artikel"
        if article_dir.exists():
            article_files = len(list(article_dir.glob("*.html")))

    return {
        "total_articles": total_articles,
        "published_articles": published_articles,
        "public_directory_exists": public_exists,
        "article_files_count": article_files,
        "sync_needed": published_articles != article_files,
    }
