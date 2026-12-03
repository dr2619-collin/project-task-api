"""Add request IDs and emit structured completion logs for HTTP requests."""

import logging
import time
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Correlate each HTTP response with one structured completion event."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming_id = Headers(scope=scope).get("x-request-id")
        request_id = incoming_id if incoming_id is not None else str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        method = scope.get("method", "")

        # This low-detail event appears only when LOG_LEVEL=DEBUG.
        logger.debug(
            "http_request_started",
            extra={
                "event": "http_request_started",
                "request_id": request_id,
                "method": method,
            },
        )

        start_time = time.perf_counter()
        status_code = 500
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal response_started, status_code
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            # Before headers are sent, ServerErrorMiddleware creates a generic
            # 500. The handler reads request_id from scope state for its header.
            if not response_started:
                status_code = 500
            raise
        finally:
            path = scope.get("path", "unmatched")
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            level = (
                logging.ERROR
                if status_code >= 500
                else logging.WARNING
                if status_code >= 400
                else logging.INFO
            )
            logger.log(
                level,
                "http_request_completed",
                extra={
                    "event": "http_request_completed",
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "status_code": status_code,
                    "duration_ms": elapsed_ms,
                },
            )
