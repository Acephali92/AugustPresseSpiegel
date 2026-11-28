"""
Media management routes for file uploads.

Provides endpoints for:
- Listing media with search/filter/sort
- Single and batch file upload
- Duplicate detection
- Media metadata updates
- Media deletion
"""

import logging
from datetime import datetime, timedelta
from math import ceil
from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Query,
    Request,
)
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, or_, func

from ..database import get_db
from ..models.user import User
from ..models.media import Media
from ..schemas.media import (
    MediaUpdate,
    MediaResponse,
    MediaList,
    MediaUploadResponse,
    MultiUploadResponse,
    UploadError,
    DuplicateCheckResponse,
    SortOrder,
    MediaSortField,
)
from ..services.auth import get_current_user, log_action
from ..services.media import MediaService, get_media_service

logger = logging.getLogger(__name__)

router = APIRouter()


def get_service() -> MediaService:
    """Dependency to get media service."""
    return get_media_service()


@router.get("/", response_model=MediaList)
async def list_media(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search in filename, alt_text, caption"),
    file_type: Optional[str] = Query(None, description="Filter by MIME type"),
    sort_by: MediaSortField = Query(MediaSortField.CREATED_AT, description="Sort field"),
    sort_order: SortOrder = Query(SortOrder.DESC, description="Sort order"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List media files with search, filter, and sort options.

    - **search**: Search in filename, original_name, alt_text, and caption
    - **file_type**: Filter by MIME type (e.g., "image/jpeg")
    - **sort_by**: Sort by created_at, file_size, or original_name
    - **sort_order**: asc or desc
    """
    query = db.query(Media)

    # Non-admins can only see their own uploads
    if not current_user.is_admin:
        query = query.filter(Media.uploaded_by == current_user.id)

    # Search filter
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Media.filename.ilike(search_pattern),
                Media.original_name.ilike(search_pattern),
                Media.alt_text.ilike(search_pattern),
                Media.caption.ilike(search_pattern),
            )
        )

    # File type filter
    if file_type:
        query = query.filter(Media.file_type == file_type)

    # Get total before pagination
    total = query.count()
    pages = ceil(total / page_size) if total > 0 else 1

    # Sorting
    sort_column = {
        MediaSortField.CREATED_AT: Media.created_at,
        MediaSortField.FILE_SIZE: Media.file_size,
        MediaSortField.ORIGINAL_NAME: Media.original_name,
    }.get(sort_by, Media.created_at)

    if sort_order == SortOrder.ASC:
        query = query.order_by(asc(sort_column))
    else:
        query = query.order_by(desc(sort_column))

    # Pagination
    media_items = (
        query
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return MediaList(
        items=media_items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.post("/upload", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    request: Request,
    file: UploadFile = File(..., description="File to upload"),
    alt_text: str = Form("", description="Alt text for accessibility"),
    caption: str = Form("", description="Image caption"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MediaService = Depends(get_service),
):
    """
    Upload a single media file.

    Performs:
    - File validation (type, size, magic bytes)
    - Duplicate detection (returns existing if found)
    - Image processing (resize, thumbnail, WebP)
    - Date-based folder organization

    Returns the created/existing media record.
    """
    # Process upload
    result = await service.save_upload(
        file=file,
        user_id=current_user.id,
        db=db,
        alt_text=alt_text or None,
        caption=caption or None,
    )

    warnings = []

    # Handle duplicate
    if result.is_duplicate and result.existing_media:
        logger.info(f"Duplicate upload returned existing: {result.existing_media.filename}")
        existing = result.existing_media
        return MediaUploadResponse(
            media=existing,
            is_duplicate=True,
            warnings=["Datei existiert bereits. Bestehende Datei wird verwendet."],
            markdown=f"![{existing.alt_text or existing.filename}]({existing.url})",
        )

    # Create database entry
    media = Media(
        filename=result.filename,
        original_name=result.original_name,
        file_path=result.file_path,
        folder_path=result.folder_path,
        file_type=result.file_type,
        file_size=result.file_size,
        width=result.width,
        height=result.height,
        sha256_hash=result.sha256_hash,
        thumbnail_path=result.thumbnail_path,
        webp_path=result.webp_path,
        alt_text=alt_text or None,
        caption=caption or None,
        uploaded_by=current_user.id,
    )

    db.add(media)
    db.commit()
    db.refresh(media)

    log_action(
        db,
        action="upload_media",
        user=current_user,
        entity_type="media",
        entity_id=media.id,
        details=f"Uploaded: {result.original_name} ({result.file_size} bytes)",
        ip_address=request.client.host if request.client else None,
    )

    logger.info(f"Media uploaded: {media.filename} by user {current_user.id}")

    return MediaUploadResponse(
        media=media,
        is_duplicate=False,
        warnings=warnings,
        markdown=f"![{media.alt_text or media.filename}]({media.url})",
    )


@router.post("/upload-multiple", response_model=MultiUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_multiple_media(
    request: Request,
    files: List[UploadFile] = File(..., description="Files to upload"),
    alt_text: str = Form("", description="Common alt text for all files"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MediaService = Depends(get_service),
):
    """
    Upload multiple media files at once.

    Processes each file independently and reports successes/failures.
    Duplicates are skipped and counted as successful (returns existing).
    """
    uploaded: List[MediaResponse] = []
    failed: List[UploadError] = []

    for file in files:
        try:
            # Process upload
            result = await service.save_upload(
                file=file,
                user_id=current_user.id,
                db=db,
                alt_text=alt_text or None,
            )

            # Handle duplicate
            if result.is_duplicate and result.existing_media:
                uploaded.append(result.existing_media)
                continue

            # Create database entry
            media = Media(
                filename=result.filename,
                original_name=result.original_name,
                file_path=result.file_path,
                folder_path=result.folder_path,
                file_type=result.file_type,
                file_size=result.file_size,
                width=result.width,
                height=result.height,
                sha256_hash=result.sha256_hash,
                thumbnail_path=result.thumbnail_path,
                webp_path=result.webp_path,
                alt_text=alt_text or None,
                uploaded_by=current_user.id,
            )

            db.add(media)
            db.commit()
            db.refresh(media)

            uploaded.append(media)

            log_action(
                db,
                action="upload_media",
                user=current_user,
                entity_type="media",
                entity_id=media.id,
                details=f"Batch upload: {result.original_name}",
                ip_address=request.client.host if request.client else None,
            )

        except HTTPException as e:
            failed.append(UploadError(
                filename=file.filename or "unknown",
                error=e.detail,
            ))
        except Exception as e:
            logger.error(f"Upload failed for {file.filename}: {e}")
            failed.append(UploadError(
                filename=file.filename or "unknown",
                error=str(e),
            ))

    return MultiUploadResponse(
        uploaded=uploaded,
        failed=failed,
        total_uploaded=len(uploaded),
        total_failed=len(failed),
    )


@router.get("/check-duplicate", response_model=DuplicateCheckResponse)
async def check_duplicate(
    sha256: str = Query(..., min_length=64, max_length=64, description="SHA256 hash of file"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MediaService = Depends(get_service),
):
    """
    Check if a file with the given hash already exists.

    Use this before uploading to avoid duplicate transfers.
    The hash should be computed client-side using SHA256.
    """
    existing = await service.check_duplicate(sha256, db)

    if existing:
        # Check access permissions
        if not current_user.is_admin and existing.uploaded_by != current_user.id:
            # User can't see this file, pretend it doesn't exist
            return DuplicateCheckResponse(is_duplicate=False, existing_media=None)

        return DuplicateCheckResponse(is_duplicate=True, existing_media=existing)

    return DuplicateCheckResponse(is_duplicate=False, existing_media=None)


@router.get("/{media_id}", response_model=MediaResponse)
async def get_media(
    media_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get media details by ID."""
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden"
        )

    # Non-admins can only see their own uploads
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Zugriff verweigert"
        )

    return media


@router.put("/{media_id}", response_model=MediaResponse)
async def update_media(
    media_id: int,
    media_update: MediaUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update media metadata (alt text, caption)."""
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden"
        )

    # Check ownership
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sie können nur Ihre eigenen Uploads bearbeiten"
        )

    update_data = media_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(media, field, value)

    db.commit()
    db.refresh(media)

    logger.info(f"Media updated: {media.id} by user {current_user.id}")

    return media


@router.delete("/{media_id}")
async def delete_media(
    media_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MediaService = Depends(get_service),
):
    """
    Delete a media file.

    Deletes all associated files (original, thumbnail, WebP)
    and the database record.
    """
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Datei nicht gefunden"
        )

    # Check ownership
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sie können nur Ihre eigenen Uploads löschen"
        )

    original_name = media.original_name

    # Delete all files (original, thumbnail, webp)
    await service.delete_media_files(media)

    # Delete database entry
    db.delete(media)
    db.commit()

    log_action(
        db,
        action="delete_media",
        user=current_user,
        entity_type="media",
        entity_id=media_id,
        details=f"Deleted: {original_name}",
        ip_address=request.client.host if request.client else None,
    )

    logger.info(f"Media deleted: {media_id} by user {current_user.id}")

    return {"message": f"Datei '{original_name}' gelöscht"}


@router.get("/stats/summary")
async def get_media_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get media library statistics.

    Admin only - returns total counts and size by type.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nur Administratoren können Statistiken abrufen"
        )

    # Total files and size
    total_query = db.query(
        func.count(Media.id).label("count"),
        func.coalesce(func.sum(Media.file_size), 0).label("size"),
    ).first()

    total_files = total_query.count if total_query else 0
    total_size = total_query.size if total_query else 0

    # Count images
    total_images = db.query(func.count(Media.id)).filter(
        Media.file_type.like("image/%")
    ).scalar() or 0

    # Count by type
    type_counts = db.query(
        Media.file_type,
        func.count(Media.id).label("count")
    ).group_by(Media.file_type).all()

    by_type = {t.file_type or "unknown": t.count for t in type_counts}

    return {
        "total_files": total_files,
        "total_size": total_size,
        "total_images": total_images,
        "by_type": by_type,
    }
