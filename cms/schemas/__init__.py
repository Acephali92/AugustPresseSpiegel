"""
Pydantic schemas for August PresseSpiegel CMS.
"""

from .user import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserResponse,
    UserInDB,
    Token,
    TokenPayload,
    LoginRequest,
)
from .article import (
    ArticleBase,
    ArticleCreate,
    ArticleUpdate,
    ArticleResponse,
    ArticleList,
    AnalysisModuleCreate,
    AnalysisModuleUpdate,
    AnalysisModuleResponse,
)
from .media import (
    MediaBase,
    MediaCreate,
    MediaUpdate,
    MediaResponse,
)

__all__ = [
    # User schemas
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserInDB",
    "Token",
    "TokenPayload",
    "LoginRequest",
    # Article schemas
    "ArticleBase",
    "ArticleCreate",
    "ArticleUpdate",
    "ArticleResponse",
    "ArticleList",
    "AnalysisModuleCreate",
    "AnalysisModuleUpdate",
    "AnalysisModuleResponse",
    # Media schemas
    "MediaBase",
    "MediaCreate",
    "MediaUpdate",
    "MediaResponse",
]
