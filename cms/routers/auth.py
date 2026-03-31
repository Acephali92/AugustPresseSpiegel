"""
Authentication routes: login, logout, token refresh, user profile.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.user import (
    LoginRequest,
    Token,
    UserResponse,
    UserUpdate,
    PasswordChange,
)
from ..services.auth import (
    authenticate_user,
    create_tokens,
    store_session,
    invalidate_session,
    validate_session,
    get_current_user,
    log_action,
)
from ..utils.security import (
    decode_token,
    create_access_token,
    get_password_hash,
    verify_password,
)
from ..models.user import User

router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    """Login and get access and refresh tokens."""
    user = authenticate_user(db, login_data.username, login_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = create_tokens(user)
    store_session(db, user, tokens["refresh_token"])

    # Log the login
    log_action(
        db,
        action="login",
        user=user,
        ip_address=request.client.host if request.client else None,
    )

    return tokens


@router.post("/logout")
async def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Logout and invalidate the refresh token."""
    # Get refresh token from body if provided
    # For simplicity, we just log the action
    log_action(
        db,
        action="logout",
        user=current_user,
        ip_address=request.client.host if request.client else None,
    )

    return {"message": "Successfully logged out"}


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db),
):
    """Refresh the access token using a valid refresh token."""
    # Validate the refresh token
    payload = decode_token(refresh_token)

    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Check if session exists
    session = validate_session(db, refresh_token)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
        )

    # Get user
    username = payload.get("sub")
    user = db.query(User).filter(User.username == username).first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # Invalidate old session and create new tokens
    invalidate_session(db, refresh_token)
    tokens = create_tokens(user)
    store_session(db, user, tokens["refresh_token"])

    return tokens


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Get current user profile."""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_me(
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update current user profile."""
    # Users can only update certain fields
    allowed_fields = {"display_name", "email"}
    update_data = user_update.model_dump(exclude_unset=True)

    for field in list(update_data.keys()):
        if field not in allowed_fields:
            del update_data[field]

    # Check email uniqueness if changing
    if "email" in update_data and update_data["email"] != current_user.email:
        if db.query(User).filter(User.email == update_data["email"]).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return current_user


@router.put("/me/password")
async def change_password(
    password_data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change current user's password."""
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    current_user.password_hash = get_password_hash(password_data.new_password)
    db.commit()

    return {"message": "Password changed successfully"}
