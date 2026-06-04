"""
Centralized configuration using pydantic-settings.

All settings are loaded from environment variables / .env file.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Database ---
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "stockai"
    database_user: str = "stockai"
    database_password: str = "stockai_dev_password"
    database_url: str = (
        "postgresql+asyncpg://stockai:stockai_dev_password@localhost:5432/stockai"
    )

    # --- Redis ---
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_url: str = "redis://localhost:6379/0"

    # --- Celery ---
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # --- Application ---
    app_debug: bool = True
    app_log_level: str = "INFO"
    app_api_prefix: str = "/api"

    # --- CORS ---
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # --- Market Data ---
    market_timezone: str = "Asia/Kolkata"
    default_exchange: str = "NSE"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def sync_database_url(self) -> str:
        """Synchronous database URL for Alembic migrations."""
        return self.database_url.replace("postgresql+asyncpg", "postgresql+psycopg")


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
