#!/usr/bin/env python3
"""
August PresseSpiegel CMS - Server startup script.

Usage:
    python run.py              # Start server
    python run.py --init       # Initialize database with admin user
"""

import argparse
import os
import sys

import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def init_database():
    """Initialize database and create admin user."""
    from cms.database import init_db, SessionLocal
    from cms.models.user import User, UserRole
    from cms.utils.security import get_password_hash
    from cms.config import get_settings

    settings = get_settings()

    print("Initializing database...")
    init_db()
    print("Database tables created.")

    # Create admin user (use settings from config.py)
    db = SessionLocal()
    try:
        admin_username = settings.admin_username
        admin_email = settings.admin_email
        admin_password = settings.admin_password

        # Check if admin exists
        existing = db.query(User).filter(User.username == admin_username).first()
        if existing:
            print(f"Admin user '{admin_username}' already exists.")
        else:
            admin = User(
                username=admin_username,
                email=admin_email,
                password_hash=get_password_hash(admin_password),
                role=UserRole.ADMIN,
                display_name="Administrator",
            )
            db.add(admin)
            db.commit()
            print(f"Admin user created: {admin_username}")
            print(f"  Email: {admin_email}")
            print(f"  Password: {admin_password}")
            print("\n  IMPORTANT: Change the password after first login!")
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="August PresseSpiegel CMS Server")
    parser.add_argument(
        "--init",
        action="store_true",
        help="Initialize database and create admin user"
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "127.0.0.1"),
        help="Host to bind to"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", "8000")),
        help="Port to bind to"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )

    args = parser.parse_args()

    if args.init:
        init_database()
        return

    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    os.makedirs("data/uploads", exist_ok=True)
    os.makedirs("public", exist_ok=True)

    print(f"\n  August PresseSpiegel CMS")
    print(f"  ========================")
    print(f"  Server: http://{args.host}:{args.port}")
    print(f"  Admin:  http://{args.host}:{args.port}/admin/")
    print(f"  API:    http://{args.host}:{args.port}/api/docs")
    print(f"\n  Press Ctrl+C to stop.\n")

    uvicorn.run(
        "cms.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()
