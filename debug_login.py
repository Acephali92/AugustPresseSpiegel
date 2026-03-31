#!/usr/bin/env python3
"""Debug script to check login issue."""

from cms.database import SessionLocal
from cms.models.user import User
from cms.utils.security import verify_password, get_password_hash
from cms.config import get_settings

settings = get_settings()

print("=== Login Debug ===\n")

# Show expected credentials
print(f"Expected credentials (from settings):")
print(f"  Username: {settings.admin_username}")
print(f"  Password: {settings.admin_password}")
print()

# Check database
db = SessionLocal()
try:
    users = db.query(User).all()
    print(f"Users in database: {len(users)}")

    for user in users:
        print(f"\n  User: {user.username}")
        print(f"    Email: {user.email}")
        print(f"    Role: {user.role}")
        print(f"    Active: {user.is_active}")
        print(f"    Hash: {user.password_hash[:20]}...")

        # Test password
        test_password = settings.admin_password
        result = verify_password(test_password, user.password_hash)
        print(f"    Password '{test_password}' matches: {result}")

        # Also test common passwords
        for pwd in ["changeme123", "admin", "password"]:
            if pwd != test_password:
                r = verify_password(pwd, user.password_hash)
                if r:
                    print(f"    Password '{pwd}' matches: {r} <-- TRY THIS!")

finally:
    db.close()

print("\n=== End Debug ===")
