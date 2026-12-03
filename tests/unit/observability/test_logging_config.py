"""Unit tests for configurable structured logging."""

import json
import logging

import pytest
from pydantic import ValidationError

from app.config import LogDestination, LogLevel, Settings, StorageBackend
from app.observability.logging_config import JsonLogFormatter, configure_app_logging


def test_json_formatter_serializes_request_fields() -> None:
    record = logging.LogRecord(
        "app.middleware.request_logging",
        logging.WARNING,
        "request_logging.py",
        10,
        "http_request_completed",
        (),
        None,
    )
    record.event = "http_request_completed"
    record.request_id = "classroom-request-1"
    record.method = "GET"
    record.route = "/api/v1/projects/{project_id}"
    record.status_code = 404
    record.duration_ms = 12.5

    payload = json.loads(JsonLogFormatter().format(record))

    assert payload["level"] == "WARNING"
    assert payload["event"] == "http_request_completed"
    assert payload["request_id"] == "classroom-request-1"
    assert payload["method"] == "GET"
    assert payload["route"] == "/api/v1/projects/{project_id}"
    assert payload["status_code"] == 404
    assert payload["duration_ms"] == 12.5


def test_file_logging_respects_configured_level(tmp_path) -> None:
    log_path = tmp_path / "logs" / "api.jsonl"
    settings = Settings(
        storage_backend=StorageBackend.MEMORY,
        log_level=LogLevel.WARNING,
        log_destination=LogDestination.FILE,
        log_file_path=str(log_path),
    )

    try:
        configure_app_logging(settings)
        logger = logging.getLogger("app.tests.logging")
        logger.debug("hidden_debug_event", extra={"event": "hidden_debug_event"})
        logger.warning("visible_warning_event", extra={"event": "visible_warning_event"})

        events = [json.loads(line) for line in log_path.read_text().splitlines()]
    finally:
        configure_app_logging(
            Settings(storage_backend=StorageBackend.MEMORY)
        )

    assert [event["event"] for event in events] == ["visible_warning_event"]
    assert events[0]["level"] == "WARNING"


def test_console_destination_uses_configured_level() -> None:
    settings = Settings(
        storage_backend=StorageBackend.MEMORY,
        log_level=LogLevel.DEBUG,
        log_destination=LogDestination.CONSOLE,
    )

    try:
        configure_app_logging(settings)
        app_logger = logging.getLogger("app")

        assert app_logger.level == logging.DEBUG
        assert len(app_logger.handlers) == 1
        assert isinstance(app_logger.handlers[0], logging.StreamHandler)
    finally:
        configure_app_logging(Settings(storage_backend=StorageBackend.MEMORY))


def test_settings_reject_unknown_log_level() -> None:
    with pytest.raises(ValidationError):
        Settings(storage_backend=StorageBackend.MEMORY, log_level="TRACE")
