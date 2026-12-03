"""Integration tests for request IDs and safe structured request logs."""

import json
from uuid import UUID

from starlette.testclient import TestClient

from app.config import LogDestination, LogLevel, Settings, StorageBackend
from app.observability.logging_config import configure_app_logging


def test_invalid_request_id_is_replaced(memory_client: TestClient) -> None:
    """Untrusted request-ID values are not copied into responses."""
    response = memory_client.get(
        "/health", headers={"X-Request-ID": "unsafe request id"}
    )

    assert response.status_code == 200
    assert response.headers["x-request-id"] != "unsafe request id"
    assert UUID(response.headers["x-request-id"])


def test_request_ids_and_logs_are_safe_and_use_route_templates(
    memory_client: TestClient,
    member_headers: dict[str, str],
    tmp_path,
) -> None:
    """Requests expose a correlation ID and omit raw IDs and credentials."""
    log_path = tmp_path / "request-events.jsonl"
    configure_app_logging(
        Settings(
            storage_backend=StorageBackend.MEMORY,
            log_level=LogLevel.DEBUG,
            log_destination=LogDestination.FILE,
            log_file_path=str(log_path),
        )
    )

    try:
        responses = [
            memory_client.get(
                f"/api/v1/projects/{project_id}",
                headers={
                    **member_headers,
                    "X-Request-ID": f"request-{project_id}",
                },
            )
            for project_id in (101, 202)
        ]
        events = [json.loads(line) for line in log_path.read_text().splitlines()]
    finally:
        configure_app_logging(Settings(storage_backend=StorageBackend.MEMORY))

    assert [response.status_code for response in responses] == [404, 404]
    assert [response.headers["x-request-id"] for response in responses] == [
        "request-101",
        "request-202",
    ]

    completed = [event for event in events if event["event"] == "http_request_completed"]
    started = [event for event in events if event["event"] == "http_request_started"]
    assert len(completed) == 2
    assert len(started) == 2
    assert {event["route"] for event in completed} == {
        "/api/v1/projects/{project_id}"
    }
    assert {event["status_code"] for event in completed} == {404}
    assert {event["level"] for event in completed} == {"WARNING"}
    assert {event["request_id"] for event in completed} == {
        "request-101",
        "request-202",
    }
    assert all(isinstance(event["duration_ms"], (int, float)) for event in completed)
    assert "member-demo-token" not in log_path.read_text()
    assert "/api/v1/projects/101" not in log_path.read_text()
