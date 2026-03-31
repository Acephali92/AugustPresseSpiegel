"""
Media management routes for file uploads.
"""

from math import ceil

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..database import get_db
from ..models.user import User
from ..models.media import Media
from ..schemas.media import MediaUpdate, MediaResponse, MediaList
from ..services.auth import get_current_user, log_action
from ..services.media import save_upload, delete_file

router = APIRouter()


@router.get("/", response_model=MediaList)
async def list_media(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all media files."""
    query = db.query(Media)

    # Non-admins can only see their own uploads
    if not current_user.is_admin:
        query = query.filter(Media.uploaded_by == current_user.id)

    total = query.count()
    pages = ceil(total / page_size)

    media_items = (
        query
        .order_by(desc(Media.created_at))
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


@router.post("/upload", response_model=MediaResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    request: Request,
    file: UploadFile = File(...),
    alt_text: str = "",
    caption: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a media file."""
    # Save the file
    file_info = await save_upload(file)

    # Create database entry
    media = Media(
        filename=file_info["filename"],
        original_name=file_info["original_name"],
        file_path=file_info["file_path"],
        file_type=file_info["file_type"],
        file_size=file_info["file_size"],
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
        details=f"Uploaded: {file_info['original_name']}",
        ip_address=request.client.host if request.client else None,
    )

    return media


@router.get("/{media_id}", response_model=MediaResponse)
async def get_media(
    media_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get media details."""
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found"
        )

    # Non-admins can only see their own uploads
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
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
            detail="Media not found"
        )

    # Check ownership
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own uploads"
        )

    update_data = media_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(media, field, value)

    db.commit()
    db.refresh(media)

    return media


@router.delete("/{media_id}")
async def delete_media(
    media_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a media file."""
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found"
        )

    # Check ownership
    if not current_user.is_admin and media.uploaded_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own uploads"
        )

    # Delete file from disk
    delete_file(media.filename)

    # Delete database entry
    original_name = media.original_name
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

    return {"message": f"Media '{original_name}' deleted"}
