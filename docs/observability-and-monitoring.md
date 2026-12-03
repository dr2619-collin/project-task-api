# Observability and Monitoring

This guide covers signals used to understand application behavior and the logging implemented in this project. Metrics, tracing, alerting, and health-check design are explained at a high level.

## Observability foundations

Observability uses signals from an application to help explain its behavior.
The main components are:

- **Logging** records individual events, such as a request completing or an
  error occurring.
- **Tracing** follows one request as it moves through application components
  and external services.
- **Metrics** measure behavior over time, such as request rates, error rates,
  and response durations.
- **Alerting** uses monitored signals, often metrics and thresholds, to notify
  people when conditions may need attention, such as a high error rate.

Monitoring reviews these signals to find errors, slowdowns, and resource
limits. This project demonstrates structured logging. It does not implement
application metrics, distributed tracing, or alerting.

## Application logs and system monitoring

- **Application logs** record events inside the API, such as a request
  completing, an error occurring, or SQLAlchemy issuing a query.
- **System monitoring** tracks the health and resource use of the environment
  around the API, such as container or host CPU and memory, disk space, and
  database connections.
- These views complement each other. Logs can explain an individual event;
  system metrics can reveal that the service or one of its dependencies is
  running out of capacity.

`docker compose logs -f api` follows the API's log output. It is useful for
watching events as they happen, but it is not a metrics dashboard or an alerting
system.

## Metrics and health checks

Metrics are numeric measurements collected over time. Examples include request
rate, error rate, response-time percentiles, CPU or memory use, and database
connection-pool use. A duration on one request log is an individual event; an
aggregated latency metric helps show how response times change across many
requests.

Health checks answer whether a service can run or should receive work:

- A **liveness check** indicates whether the application process is running
  well enough to continue.
- A **readiness check** indicates whether the application can handle requests,
  including whether critical dependencies such as PostgreSQL are available.

This API's `GET /health` currently confirms only that the API process responds;
it does not check PostgreSQL. The PostgreSQL health check in `compose.yaml` is
separate: it checks whether PostgreSQL accepts connections before Compose
starts the API. A public health response should report an unavailable status
without exposing internal error details or credentials.

Metrics can also trigger alerts when a measured value crosses a threshold, such
as a sustained increase in errors or database connection use. This project
does not collect those metrics, display them in a dashboard, or configure
alerts.

## Logging

Logs help developers and operators investigate production behavior and
diagnose failures. Structured fields make events searchable and requests
correlatable. Avoid logging secrets or sensitive request data.

### Configure logging during application startup

The startup sequence is:

1. Uvicorn loads `app/observability/uvicorn-logging.json`. Its earliest startup
   messages go to the console.
2. FastAPI enters its lifespan. `Settings()` reads and validates environment
   variables and `.env`, then `main.py` calls
   `configure_app_logging(settings)`.
3. `configure_app_logging()` sets up the application loggers in this order:
   - Gets the `app`, `sqlalchemy.engine`, `uvicorn`, `uvicorn.error`, and
     `uvicorn.access` logger objects.
   - Removes existing handler attachments and closes each distinct handler
     once.
   - Creates one handler for the configured console or file destination and
     attaches the JSON formatter.
   - Attaches that handler to `app`, the `uvicorn` parent, and SQLAlchemy.
     Uvicorn's child loggers have no handlers of their own; `NOTSET` and
     `propagate=True` make them inherit the parent level and handler.
4. `main.py` records `application_settings_loaded`. The event includes
   effective settings, with database credentials and demo tokens redacted.

### Request middleware

FastAPI does not automatically log request duration, and Uvicorn access logs do
not include it. `RequestLoggingMiddleware` adds timing and a request ID to
correlate responses with log events. It is registered in `app/main.py`:

```python
# This outer HTTP middleware assigns request IDs and records final responses.
app.add_middleware(RequestLoggingMiddleware)
```

For each HTTP request, it uses the supplied `X-Request-ID` or creates a UUID
if the header is absent. It stores the ID in the request scope, adds it to the
response headers, and captures the response status. When the application
returns, it logs the method, request path, status, and elapsed duration. The
same ID is returned with Problem Details errors. Completion records use `INFO`
for status codes below `400`, `WARNING` for `4xx`, and `ERROR` for `5xx`;
request-start records appear at `DEBUG`. WebSocket scopes pass through without
request logging.

For example, a completion event looks like this:

```json
{
  "timestamp": "2026-11-01T15:20:30.125Z",
  "level": "INFO",
  "logger": "app.middleware.request_logging",
  "event": "http_request_completed",
  "request_id": "classroom-request-1",
  "method": "GET",
  "path": "/api/v1/projects/17",
  "status_code": 200,
  "duration_ms": 18.42
}
```

The middleware logs the request path, including resource IDs, but omits query
strings, request and response bodies, and Bearer tokens. Uvicorn access logs
are also enabled; they add the client address and raw request target, which may
include a query string. Avoid putting secrets in query parameters. WebSocket
message content is not logged.

Unexpected server exceptions produce an additional error event with a
traceback. The client receives a generic Problem Details error response.
Restrict access to server logs and avoid placing secrets in exception messages.

### Logger levels and destinations

After startup, these loggers share the configured JSON handler and output
destination:

| Logger | Level source | How records reach the handler |
|---|---|---|
| `app` and its child loggers | `LOG_LEVEL` | The `app` logger owns the shared handler. |
| `uvicorn` parent | `LOG_LEVEL` | The parent logger owns the shared handler. |
| `uvicorn.error` and `uvicorn.access` | Inherit from `uvicorn` | `NOTSET` and `propagate=True` pass records to the parent. |
| `sqlalchemy.engine` | `DATABASE_SQL_LOG_LEVEL` | Uses the same handler with its own threshold. |

`NOTSET` lets Uvicorn child loggers inherit the parent level, so `LOG_LEVEL`
controls them too. In production, operators may adjust an individual library
logger's level while investigating an issue.

### Configuration settings

Settings come from environment variables and, for a local run, `.env`:

| Setting | Values | Default | Purpose |
|---|---|---|---|
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` | Application and Uvicorn threshold |
| `DATABASE_SQL_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `WARNING` | SQLAlchemy SQL threshold |
| `LOG_DESTINATION` | `console`, `file` | `console` | Output destination after startup |
| `LOG_FILE_PATH` | A local path | `logs/project-task-api.log` | File destination when `LOG_DESTINATION=file` |

### Add a logger to an application module

In an application file, create a logger using that module's name, then call it
where an event occurs:

```python
import logging

logger = logging.getLogger(__name__)

# Inside a function, after the project is created:
logger.info("project_created", extra={"request_id": request_id})
```

The logger name identifies the Python module; the logging configuration
supplies the JSON format and destination. Do not add a handler in each module.
The formatter includes structured fields supplied through `extra` at the
logging call, so each component chooses the context it records. Keep those
values JSON-serializable and safe to log; Python's internal `LogRecord` fields
are not copied into the output.

The `DATABASE_SQL_LOG_LEVEL` setting controls SQLAlchemy's `sqlalchemy.engine`
logger independently from `LOG_LEVEL`. `WARNING` suppresses routine SQL,
`INFO` logs statements and bound parameter values, and `DEBUG` also logs result
rows. `ERROR` and `CRITICAL` show only messages at those severities. This
controls SQLAlchemy logs in the API process, not PostgreSQL server logs. The
engine uses `echo=False` so SQL records use the shared handler. `.env.example`
uses `INFO`; the application default is `WARNING`.

For a local API run, change values in `.env` and restart the server. With
`LOG_DESTINATION=console`, logs appear in the terminal. With
`LOG_DESTINATION=file`, post-startup logs are JSON lines in the configured
file. File output rotates after approximately 1 MB and retains three older
files. The `logs/` directory is ignored by Git.

Compose sets `LOG_DESTINATION=console` so the API writes logs to standard
output, where Docker can collect them and `docker compose logs -f api` can show
them. This avoids relying on files inside a replaceable container; persistent
file logging would require mounted storage or an external logging service.
Compose prefixes displayed lines with the service name; that prefix is not part
of each JSON log record.

For the runnable Module 12 scenarios, see [Logging and Docker Demonstrations](observability-and-docker-demos.md).
