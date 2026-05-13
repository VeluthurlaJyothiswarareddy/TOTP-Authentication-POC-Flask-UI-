"""
Application configuration loaded from environment variables.
Uses sensible defaults for local development only.
"""
import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Centralized settings used across the app (injected where needed)."""

    secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-in-production")
    fernet_key: str = os.getenv("FERNET_KEY", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./totp_auth.db")
    app_name: str = os.getenv("APP_NAME", "TOTP Auth POC")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance (singleton per process)."""
    return Settings()
