"""
Configuration settings for August PresseSpiegel CMS.
"""

from pathlib import Path
from functools import lru_cache
from typing import Set

from pydantic_settings import BaseSettings, SettingsConfigDict


# Berechne base_dir einmalig auf Modul-Ebene
# __file__ ist cms/config.py, also parent.parent ist das Projekt-Root
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # Database
    database_url: str = "sqlite:///./data/database.db"

    # Server
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = True

    # Site
    site_url: str = "https://augustpressespiegel.de"
    site_name: str = "August PresseSpiegel"

    # Admin credentials (für --init)
    admin_username: str = "admin"
    admin_email: str = "admin@augustpressespiegel.de"
    admin_password: str = "change-this-password"

    # Upload settings
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: Set[str] = {"png", "jpg", "jpeg", "gif", "webp", "svg"}

    # Image processing settings
    max_image_width: int = 2000       # Max width before resize
    max_image_height: int = 2000      # Max height before resize
    thumbnail_width: int = 300        # Thumbnail width
    thumbnail_height: int = 300       # Thumbnail height
    image_quality: int = 85           # JPEG/WebP quality (1-100)
    convert_to_webp: bool = True      # Generate WebP versions
    enable_duplicate_detection: bool = True  # Check for duplicate files
    organize_by_date: bool = True     # Use YYYY/MM folder structure

    # Pydantic v2 Konfiguration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="CMS_",  # All settings configurable via CMS_* environment variables
        extra="ignore"  # Ignoriert unbekannte Felder in .env
    )

    # Pfade als Properties (nicht als Klassenattribute)
    @property
    def base_dir(self) -> Path:
        """Projekt-Root-Verzeichnis."""
        return BASE_DIR

    @property
    def data_dir(self) -> Path:
        """Daten-Verzeichnis."""
        return BASE_DIR / "data"

    @property
    def uploads_dir(self) -> Path:
        """Upload-Verzeichnis."""
        return BASE_DIR / "data" / "uploads"

    @property
    def templates_dir(self) -> Path:
        """Templates-Verzeichnis."""
        return BASE_DIR / "templates"

    @property
    def public_dir(self) -> Path:
        """Public-Verzeichnis (generierte statische Seite)."""
        return BASE_DIR / "public"

    @property
    def admin_dir(self) -> Path:
        """Admin-Panel-Verzeichnis."""
        return BASE_DIR / "admin"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
