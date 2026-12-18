"""Application configuration.

Change SECRET_KEY in a real deployment. The default is only for local college demos.
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "local-demo-secret-change-in-production")
    DATABASE = os.environ.get(
        "DATABASE_PATH", str(BASE_DIR / "database" / "database.db")
    )
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload limit
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    CSRF_ENABLED = True
    SEED_DEMO_DATA = os.environ.get("SEED_DEMO_DATA", "true").lower() == "true"
    CURRENCY = "₹"
