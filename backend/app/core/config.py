"""
Application settings, read from the environment or backend/.env.
"""

import secrets
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with validation."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    app_name: str = Field(default="Shiphny AI Support", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./shiphny.db",
        description="Database connection URL"
    )
    database_url_sync: str = Field(
        default="sqlite:///./shiphny.db",
        description="Sync database connection URL for alembic"
    )
    database_echo: bool = Field(default=False, description="Log SQL queries")
    
    # Security
    # Random when unset, so tokens stop working after a restart but can never be forged.
    secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32), description="JWT secret"
    )
    access_token_expire_minutes: int = Field(default=60 * 24, description="Token expiration")
    
    # CORS
    cors_origins: list[str] = Field(default=["*"], description="Allowed CORS origins")
    
    @property
    def async_database_url(self) -> str:
        """Ensure database URL is async compatible."""
        url = self.database_url
        if url.startswith("sqlite://") and "aiosqlite" not in url:
            url = url.replace("sqlite://", "sqlite+aiosqlite://")
        return url


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
