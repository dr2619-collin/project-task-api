"""Configure JSON logging for application and database records."""

import json
import logging
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from sqlalchemy.engine import make_url

from app.config import LogDestination, Settings


_STANDARD_LOG_RECORD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "asctime",
    "message",
}
# Uvicorn's ANSI-formatted message is for terminals, not structured JSON logs.
_IGNORED_LOG_RECORD_FIELDS = {"color_message"}
# Rotate the active log file at about 1 MB to limit its size.
LOG_FILE_MAX_BYTES = 1_000_000
# Retain three rotated files so recent log history remains available.
LOG_FILE_BACKUP_COUNT = 3


class JsonLogFormatter(logging.Formatter):
    """Serialize log messages and caller-provided context as JSON lines."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(record.created, timezone.utc)
        payload: dict[str, Any] = {
            "timestamp": timestamp.isoformat(timespec="milliseconds").replace(
                "+00:00", "Z"
            ),
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(record, "event", record.getMessage()),
        }

        # Include structured context selected by each logging call while
        # excluding Python's standard LogRecord implementation attributes.
        for field, value in record.__dict__.items():
            if (
                field not in _STANDARD_LOG_RECORD_FIELDS
                and field not in _IGNORED_LOG_RECORD_FIELDS
                and field not in payload
            ):
                payload[field] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def safe_settings_summary(settings: Settings) -> dict[str, Any]:
    """Return effective settings for startup logging without credential values."""
    database_target = None
    if settings.database_url:
        url = make_url(settings.database_url)
        database_target = {
            "driver": url.drivername,
            "host": url.host,
            "port": url.port,
            "database": url.database,
        }

    # Keep this list explicit so newly added settings are not logged by accident.
    return {
        "storage_backend": settings.storage_backend.value,
        "database_target": database_target,
        "database_sql_log_level": settings.database_sql_log_level.value,
        "sync_threadpool_size": settings.sync_threadpool_size,
        "log_level": settings.log_level.value,
        "log_destination": settings.log_destination.value,
        "log_file_path": settings.log_file_path,
        "demo_member_token": "[redacted]",
        "demo_admin_token": "[redacted]",
    }


def configure_app_logging(settings: Settings) -> None:
    """Configure shared JSON handlers for app, Uvicorn, and SQLAlchemy logs."""
    app_logger = logging.getLogger("app")
    sqlalchemy_logger = logging.getLogger("sqlalchemy.engine")
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_loggers = (
        logging.getLogger("uvicorn.error"),
        logging.getLogger("uvicorn.access"),
    )
    managed_loggers = (
        app_logger,
        sqlalchemy_logger,
        uvicorn_logger,
        *uvicorn_loggers,
    )

    # A shared handler may be attached to several loggers. Remove every
    # attachment, then close each distinct handler once before reconfiguration.
    existing_handlers = {
        existing_handler
        for logger in managed_loggers
        for existing_handler in logger.handlers
    }
    for logger in managed_loggers:
        for existing_handler in logger.handlers[:]:
            logger.removeHandler(existing_handler)
    for existing_handler in existing_handlers:
        existing_handler.close()

    # Create the replacement handler for the configured file or console output.
    if settings.log_destination is LogDestination.FILE:
        log_path = Path(settings.log_file_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handler: logging.Handler = RotatingFileHandler(
            log_path,
            maxBytes=LOG_FILE_MAX_BYTES,
            backupCount=LOG_FILE_BACKUP_COUNT,
            encoding="utf-8",
        )
    else:
        # Console output is the default and works naturally with container logs.
        handler = logging.StreamHandler(sys.stdout)

    handler.setFormatter(JsonLogFormatter())
    configured_level = getattr(logging, settings.log_level.value)
    database_sql_level = getattr(logging, settings.database_sql_log_level.value)

    for logger in (app_logger, uvicorn_logger):
        logger.addHandler(handler)
        logger.setLevel(configured_level)
        logger.propagate = False

    # Child loggers pass records to the single configured Uvicorn parent handler.
    for logger in uvicorn_loggers:
        logger.setLevel(logging.NOTSET)
        logger.propagate = True

    sqlalchemy_logger.addHandler(handler)
    sqlalchemy_logger.setLevel(database_sql_level)
    sqlalchemy_logger.propagate = False
