"""Validated application settings and configuration values."""

from enum import StrEnum

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageBackend(StrEnum):
    """Persistence implementations supported by the application."""

    DATABASE = "database"
    MEMORY = "memory"


class LogLevel(StrEnum):
    """Application log thresholds available to local and container runs."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogDestination(StrEnum):
    """Supported destinations for application log events."""

    CONSOLE = "console"
    FILE = "file"


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables and .env."""

    database_url: str | None = None
    database_sql_log_level: LogLevel = LogLevel.WARNING
    storage_backend: StorageBackend = StorageBackend.DATABASE
    sync_threadpool_size: int = Field(default=40, ge=1)
    log_level: LogLevel = LogLevel.INFO
    log_destination: LogDestination = LogDestination.CONSOLE
    log_file_path: str = "logs/project-task-api.log"
    demo_member_token: str = "member-demo-token"
    demo_admin_token: str = "admin-demo-token"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def require_database_url_for_database_backend(self) -> "Settings":
        """Require database credentials only when PostgreSQL is selected."""

        if self.storage_backend is StorageBackend.DATABASE and not self.database_url:
            raise ValueError(
                "DATABASE_URL is required when STORAGE_BACKEND=database"
            )
        return self
