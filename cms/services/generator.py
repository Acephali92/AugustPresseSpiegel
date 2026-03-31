"""
Static site generator service.
Converts database content to static HTML files.
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models.article import Article, ArticleStatus

settings = get_settings()


class SiteGenerator:
    """Static site generator for August PresseSpiegel."""

    def __init__(self, db: Session):
        self.db = db
        self.env = Environment(
            loader=FileSystemLoader(settings.templates_dir),
            autoescape=select_autoescape(["html", "xml"]),
        )
        self.md = markdown.Markdown(
            extensions=[
                "extra",
                "smarty",
                "meta",
                "toc",
            ]
        )

    def render_markdown(self, text: str) -> str:
        """Convert Markdown to HTML."""
        self.md.reset()
        return self.md.convert(text)

    def get_published_articles(self) -> List[Article]:
        """Get all published articles."""
        return (
            self.db.query(Article)
            .filter(Article.status == ArticleStatus.PUBLISHED)
            .order_by(Article.published_at.desc())
            .all()
        )

    def get_featured_articles(self) -> List[Article]:
        """Get featured articles for front page."""
        return (
            self.db.query(Article)
            .filter(
                Article.status == ArticleStatus.PUBLISHED,
                Article.featured == True
            )
            .order_by(Article.featured_position)
            .limit(6)
            .all()
        )

    def get_recent_articles(self, limit: int = 10) -> List[Article]:
        """Get recent published articles."""
        return (
            self.db.query(Article)
            .filter(Article.status == ArticleStatus.PUBLISHED)
            .order_by(Article.published_at.desc())
            .limit(limit)
            .all()
        )

    def build_article(self, article: Article) -> str:
        """Build a single article page and return HTML content."""
        template = self.env.get_template("article.html")

        # Convert body and modules from Markdown to HTML
        body_html = self.render_markdown(article.body)
        modules_html = []
        for module in article.modules:
            modules_html.append({
                "type": module.module_type.value,
                "header": module.header,
                "title": module.title,
                "content": self.render_markdown(module.content) if module.content else "",
            })

        html = template.render(
            article=article,
            body_html=body_html,
            modules=modules_html,
            site_name=settings.site_name,
            site_url=settings.site_url,
            generated_at=datetime.utcnow(),
        )

        return html

    def build_index(self) -> str:
        """Build the front page."""
        template = self.env.get_template("index.html")

        featured = self.get_featured_articles()
        recent = self.get_recent_articles(10)

        # Prepare article data with HTML lead
        for article in featured + recent:
            if article.lead_paragraph:
                article._lead_html = self.render_markdown(article.lead_paragraph)
            else:
                article._lead_html = ""

        html = template.render(
            featured_articles=featured,
            recent_articles=recent,
            site_name=settings.site_name,
            site_url=settings.site_url,
            generated_at=datetime.utcnow(),
        )

        return html

    def build_archive(self) -> str:
        """Build the archive page."""
        template = self.env.get_template("archiv.html")
        articles = self.get_published_articles()

        html = template.render(
            articles=articles,
            site_name=settings.site_name,
            site_url=settings.site_url,
            generated_at=datetime.utcnow(),
        )

        return html

    def copy_static_assets(self):
        """Copy CSS, images, and other static assets to public directory."""
        # Copy CSS
        css_src = settings.base_dir / "css"
        css_dst = settings.public_dir / "css"
        if css_src.exists():
            if css_dst.exists():
                shutil.rmtree(css_dst)
            shutil.copytree(css_src, css_dst)

        # Copy assets
        assets_src = settings.base_dir / "assets"
        assets_dst = settings.public_dir / "assets"
        if assets_src.exists():
            if assets_dst.exists():
                shutil.rmtree(assets_dst)
            shutil.copytree(assets_src, assets_dst)

        # Copy uploads (media)
        uploads_src = settings.uploads_dir
        uploads_dst = settings.public_dir / "uploads"
        if uploads_src.exists():
            if uploads_dst.exists():
                shutil.rmtree(uploads_dst)
            shutil.copytree(uploads_src, uploads_dst)

        # Copy root files
        root_files = ["manifest.json", "robots.txt", "sitemap.xml"]
        for filename in root_files:
            src = settings.base_dir / filename
            dst = settings.public_dir / filename
            if src.exists():
                shutil.copy2(src, dst)

    def build_single_article(self, article_id: int) -> Optional[str]:
        """Build a single article page by ID."""
        article = self.db.query(Article).filter(Article.id == article_id).first()
        if not article or article.status != ArticleStatus.PUBLISHED:
            return None

        # Generate HTML
        html = self.build_article(article)

        # Write to file
        article_dir = settings.public_dir / "artikel"
        article_dir.mkdir(parents=True, exist_ok=True)
        output_path = article_dir / f"{article.slug}.html"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return str(output_path)

    def build_all(self) -> dict:
        """Build the entire static site."""
        settings.public_dir.mkdir(parents=True, exist_ok=True)

        results = {
            "articles": 0,
            "pages": [],
            "errors": [],
        }

        # Build index
        try:
            index_html = self.build_index()
            with open(settings.public_dir / "index.html", "w", encoding="utf-8") as f:
                f.write(index_html)
            results["pages"].append("index.html")
        except Exception as e:
            results["errors"].append(f"index.html: {str(e)}")

        # Build archive
        try:
            archive_html = self.build_archive()
            with open(settings.public_dir / "archiv.html", "w", encoding="utf-8") as f:
                f.write(archive_html)
            results["pages"].append("archiv.html")
        except Exception as e:
            results["errors"].append(f"archiv.html: {str(e)}")

        # Build articles
        article_dir = settings.public_dir / "artikel"
        article_dir.mkdir(parents=True, exist_ok=True)

        articles = self.get_published_articles()
        for article in articles:
            try:
                html = self.build_article(article)
                output_path = article_dir / f"{article.slug}.html"
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(html)
                results["articles"] += 1
            except Exception as e:
                results["errors"].append(f"artikel/{article.slug}.html: {str(e)}")

        # Copy static assets
        try:
            self.copy_static_assets()
        except Exception as e:
            results["errors"].append(f"static assets: {str(e)}")

        # Copy existing static pages (impressum, datenschutz, 404)
        static_pages = ["impressum.html", "datenschutz.html", "404.html"]
        for page in static_pages:
            src = settings.base_dir / page
            if src.exists():
                try:
                    shutil.copy2(src, settings.public_dir / page)
                    results["pages"].append(page)
                except Exception as e:
                    results["errors"].append(f"{page}: {str(e)}")

        return results
