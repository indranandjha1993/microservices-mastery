"""
Configuration Management
Using Pydantic Settings for environment-based configuration.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Uses .env file for local development, environment variables in production.
    """

    # Service information
    service_name: str = "user-service"
    service_version: str = "1.0.0"
    environment: str = "development"  # development, staging, production

    # Database
    database_url: str = "sqlite+aiosqlite:///./users.db"
    database_echo: bool = False  # Log SQL queries

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # json or text

    # API
    api_title: str = "User Service API"
    api_version: str = "v1"
    api_prefix: str = "/api/v1"
    debug: bool = False

    # CORS
    cors_origins: list[str] = ["*"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    reload: bool = False

    # Features
    enable_docs: bool = True
    enable_redoc: bool = True

    class Config:
        """Pydantic config."""
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    """
    Get application settings with caching.
    Ensures single instance is created and reused.
    """
    return Settings()


# Settings instances
settings = get_settings()


def validate_settings():
    """Validate settings on startup."""
    if settings.environment not in {"development", "staging", "production"}:
        raise ValueError(f"Invalid environment: {settings.environment}")

    if settings.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ValueError(f"Invalid log level: {settings.log_level}")

    if settings.database_url == "sqlite+aiosqlite:///./users.db" and settings.environment == "production":
        raise ValueError("SQLite database not suitable for production")
