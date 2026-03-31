"""
FastAPI application entry point for August PresseSpiegel CMS.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .database import init_db
from .routers import auth, users, articles, media, generator

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events."""
    # Startup: Erstelle Verzeichnisse und initialisiere DB
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    settings.public_dir.mkdir(parents=True, exist_ok=True)
    settings.admin_dir.mkdir(parents=True, exist_ok=True)

    # Initialisiere Datenbank
    init_db()

    # Debug-Ausgabe der Pfade
    if settings.debug:
        print(f"  Base Dir:    {settings.base_dir}")
        print(f"  Admin Dir:   {settings.admin_dir}")
        print(f"  Public Dir:  {settings.public_dir}")
        print(f"  Uploads Dir: {settings.uploads_dir}")

    yield
    # Shutdown: Hier könnten Cleanup-Aufgaben stehen


# Create FastAPI app
app = FastAPI(
    title="August PresseSpiegel CMS",
    description="Content Management System for media-critical journalism",
    version="1.0.0",
    docs_url="/api/docs" if settings.debug else None,
    redoc_url="/api/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# CORS middleware (for admin panel)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else [settings.site_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers ZUERST (höchste Priorität)
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(articles.router, prefix="/api/articles", tags=["Articles"])
app.include_router(media.router, prefix="/api/media", tags=["Media"])
app.include_router(generator.router, prefix="/api/generator", tags=["Generator"])


# Health Check Endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "paths": {
            "base_dir": str(settings.base_dir),
            "admin_dir": str(settings.admin_dir),
            "public_dir": str(settings.public_dir),
        }
    }


# Mount static files NACH den API-Routen
# Reihenfolge: Spezifischere Pfade zuerst, Root-Mount zuletzt

# 1. Uploads (am spezifischsten)
app.mount("/uploads", StaticFiles(directory=settings.uploads_dir), name="uploads")

# 2. Admin Panel
app.mount("/admin", StaticFiles(directory=settings.admin_dir, html=True), name="admin")

# 3. CSS-Ordner (im Root, nicht in public/)
app.mount("/css", StaticFiles(directory=settings.base_dir / "css"), name="css")

# 4. Assets-Ordner (im Root, nicht in public/)
app.mount("/assets", StaticFiles(directory=settings.base_dir / "assets"), name="assets")

# 5. Root/Public (MUSS zuletzt kommen, da es "/" abfängt)
app.mount("/", StaticFiles(directory=settings.public_dir, html=True), name="public")
