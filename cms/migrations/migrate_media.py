#!/usr/bin/env python3
"""
Media Migration Script

This script performs the following migrations:
1. Adds new columns to the media table (width, height, sha256_hash, etc.)
2. Moves existing files to date-based folder structure (YYYY/MM/)
3. Generates thumbnails and WebP variants for existing images
4. Computes SHA256 hashes and dimensions for all existing files
5. Updates database records with new paths and metadata

Usage:
    python -m cms.migrations.migrate_media

    Or run directly:
    python cms/migrations/migrate_media.py

Options:
    --dry-run    Preview changes without modifying files or database
    --skip-files Skip file operations (only update database schema)
"""

import argparse
import hashlib
import io
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add project root to path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from PIL import Image
except ImportError:
    print("Error: Pillow is required. Install with: pip install Pillow")
    sys.exit(1)


# Configuration
THUMBNAIL_SIZE = (300, 300)
IMAGE_QUALITY = 85
MAX_IMAGE_WIDTH = 2000
MAX_IMAGE_HEIGHT = 2000


def get_database_path() -> Path:
    """Get the database path."""
    return project_root / "data" / "database.db"


def get_uploads_dir() -> Path:
    """Get the uploads directory."""
    return project_root / "data" / "uploads"


def column_exists(cursor: sqlite3.Cursor, table: str, column: str) -> bool:
    """Check if a column exists in a table."""
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    return column in columns


def add_schema_columns(cursor: sqlite3.Cursor, dry_run: bool = False) -> None:
    """Add new columns to the media table."""
    columns_to_add = [
        ("width", "INTEGER"),
        ("height", "INTEGER"),
        ("sha256_hash", "VARCHAR(64)"),
        ("thumbnail_path", "VARCHAR(500)"),
        ("webp_path", "VARCHAR(500)"),
        ("folder_path", "VARCHAR(100)"),
    ]

    for col_name, col_type in columns_to_add:
        if not column_exists(cursor, "media", col_name):
            sql = f"ALTER TABLE media ADD COLUMN {col_name} {col_type}"
            if dry_run:
                print(f"  [DRY-RUN] Would execute: {sql}")
            else:
                cursor.execute(sql)
                print(f"  Added column: {col_name}")
        else:
            print(f"  Column already exists: {col_name}")

    # Create index on sha256_hash if it doesn't exist
    if not dry_run:
        try:
            cursor.execute("CREATE INDEX IF NOT EXISTS ix_media_sha256_hash ON media(sha256_hash)")
            print("  Created index on sha256_hash")
        except sqlite3.OperationalError:
            print("  Index on sha256_hash already exists")


def compute_sha256(file_path: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def get_image_dimensions(file_path: Path) -> Optional[tuple]:
    """Get image dimensions."""
    try:
        with Image.open(file_path) as img:
            return img.size
    except Exception:
        return None


def generate_thumbnail(source_path: Path, thumb_path: Path) -> bool:
    """Generate a thumbnail for an image."""
    try:
        with Image.open(source_path) as img:
            # Convert to RGB if necessary (for JPEG compatibility)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            # Create thumbnail (maintains aspect ratio)
            img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
            img.save(thumb_path, quality=IMAGE_QUALITY, optimize=True)
            return True
    except Exception as e:
        print(f"    Warning: Could not generate thumbnail: {e}")
        return False


def generate_webp(source_path: Path, webp_path: Path) -> bool:
    """Convert an image to WebP format."""
    try:
        with Image.open(source_path) as img:
            # Convert to RGB if necessary
            if img.mode in ("RGBA", "P", "LA"):
                # Keep alpha for WebP
                if img.mode == "P":
                    img = img.convert("RGBA")
            elif img.mode != "RGB":
                img = img.convert("RGB")

            img.save(webp_path, "WEBP", quality=IMAGE_QUALITY, optimize=True)
            return True
    except Exception as e:
        print(f"    Warning: Could not generate WebP: {e}")
        return False


def migrate_file(
    file_path: Path,
    uploads_dir: Path,
    created_at: datetime,
    dry_run: bool = False
) -> tuple:
    """
    Migrate a single file to the new folder structure.

    Returns: (new_folder_path, thumbnail_path, webp_path)
    """
    if not file_path.exists():
        print(f"    Warning: File not found: {file_path}")
        return None, None, None

    # Determine new folder structure based on creation date
    folder_path = f"{created_at.year}/{created_at.month:02d}"
    new_dir = uploads_dir / folder_path
    new_file_path = new_dir / file_path.name

    # Prepare paths for variants
    thumb_name = f"thumb_{file_path.name}"
    thumb_path = new_dir / thumb_name

    webp_name = f"{file_path.stem}.webp"
    webp_path = new_dir / webp_name

    if dry_run:
        print(f"    [DRY-RUN] Would move to: {new_file_path}")
        return folder_path, str(thumb_path), str(webp_path)

    # Create directory
    new_dir.mkdir(parents=True, exist_ok=True)

    # Move file if not already in correct location
    if file_path != new_file_path:
        if new_file_path.exists():
            print(f"    Warning: Target already exists, skipping move: {new_file_path}")
        else:
            shutil.move(str(file_path), str(new_file_path))
            print(f"    Moved to: {folder_path}/{file_path.name}")

    # Generate thumbnail and WebP for images
    actual_thumb_path = None
    actual_webp_path = None

    # Check if it's an image
    extension = file_path.suffix.lower()
    if extension in [".png", ".jpg", ".jpeg", ".gif", ".webp"]:
        source = new_file_path if new_file_path.exists() else file_path

        if not thumb_path.exists():
            if generate_thumbnail(source, thumb_path):
                actual_thumb_path = str(thumb_path)
                print(f"    Generated thumbnail")
        else:
            actual_thumb_path = str(thumb_path)

        if extension != ".webp" and not webp_path.exists():
            if generate_webp(source, webp_path):
                actual_webp_path = str(webp_path)
                print(f"    Generated WebP")
        elif webp_path.exists():
            actual_webp_path = str(webp_path)

    return folder_path, actual_thumb_path, actual_webp_path


def migrate_media_records(
    cursor: sqlite3.Cursor,
    uploads_dir: Path,
    dry_run: bool = False
) -> None:
    """Migrate all media records."""
    cursor.execute("""
        SELECT id, filename, file_path, created_at, sha256_hash, folder_path
        FROM media
    """)
    records = cursor.fetchall()

    print(f"\nMigrating {len(records)} media records...")

    for record in records:
        media_id, filename, file_path_str, created_at_str, existing_hash, existing_folder = record

        print(f"\n  Processing: {filename}")

        # Parse created_at
        try:
            created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            created_at = datetime.utcnow()

        # Get current file path
        file_path = Path(file_path_str)
        if not file_path.is_absolute():
            file_path = uploads_dir / filename

        # Skip if already migrated
        if existing_folder and existing_hash:
            print(f"    Already migrated, skipping")
            continue

        # Compute hash if not exists
        if not existing_hash and file_path.exists():
            sha256_hash = compute_sha256(file_path)
            print(f"    Computed hash: {sha256_hash[:16]}...")
        else:
            sha256_hash = existing_hash

        # Get dimensions
        dimensions = get_image_dimensions(file_path) if file_path.exists() else None
        width = dimensions[0] if dimensions else None
        height = dimensions[1] if dimensions else None
        if dimensions:
            print(f"    Dimensions: {width}x{height}")

        # Migrate file location
        folder_path, thumb_path, webp_path = migrate_file(
            file_path, uploads_dir, created_at, dry_run
        )

        # Update new file path
        if folder_path:
            new_file_path = uploads_dir / folder_path / filename
        else:
            new_file_path = file_path

        # Update database record
        if not dry_run:
            cursor.execute("""
                UPDATE media
                SET
                    file_path = ?,
                    folder_path = ?,
                    sha256_hash = ?,
                    width = ?,
                    height = ?,
                    thumbnail_path = ?,
                    webp_path = ?
                WHERE id = ?
            """, (
                str(new_file_path),
                folder_path,
                sha256_hash,
                width,
                height,
                thumb_path,
                webp_path,
                media_id
            ))


def main():
    """Main migration entry point."""
    parser = argparse.ArgumentParser(description="Migrate media database and files")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying files or database"
    )
    parser.add_argument(
        "--skip-files",
        action="store_true",
        help="Skip file operations (only update database schema)"
    )
    args = parser.parse_args()

    db_path = get_database_path()
    uploads_dir = get_uploads_dir()

    print("=" * 60)
    print("August PresseSpiegel - Media Migration")
    print("=" * 60)
    print(f"\nDatabase: {db_path}")
    print(f"Uploads:  {uploads_dir}")

    if args.dry_run:
        print("\n*** DRY RUN MODE - No changes will be made ***\n")

    if not db_path.exists():
        print(f"\nError: Database not found at {db_path}")
        print("Run 'python run.py --init' first to create the database.")
        sys.exit(1)

    # Connect to database
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    try:
        # Step 1: Add new columns
        print("\n1. Updating database schema...")
        add_schema_columns(cursor, args.dry_run)

        if not args.dry_run:
            conn.commit()

        # Step 2: Migrate existing records
        if not args.skip_files:
            print("\n2. Migrating media files and records...")
            migrate_media_records(cursor, uploads_dir, args.dry_run)

            if not args.dry_run:
                conn.commit()
        else:
            print("\n2. Skipping file migration (--skip-files)")

        print("\n" + "=" * 60)
        if args.dry_run:
            print("DRY RUN COMPLETE - No changes were made")
        else:
            print("MIGRATION COMPLETE")
        print("=" * 60)

    except Exception as e:
        print(f"\nError during migration: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
