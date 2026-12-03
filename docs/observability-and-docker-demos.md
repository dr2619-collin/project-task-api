# Logging and Docker Demonstrations

These steps demonstrate the logging options and local Docker setup. For the concepts behind them, see [Observability and Monitoring](observability-and-monitoring.md) and [Docker and Deployment](docker-and-deployment.md).

## Logging demonstrations

Copy `.env.example` to `.env` if you have not already done so. Use Swagger UI
at `http://localhost:8000/docs` to send requests. Restart or recreate the API
after changing `.env` values.

### 1. Run the API and PostgreSQL in Docker

Build the API image if needed, then start the API and PostgreSQL containers in
the foreground. This terminal displays logs from both:

```bash
docker compose up --build
```

In another terminal, check the running containers and the images used by this
Compose project:

```bash
docker compose ps
docker compose images
```

- `docker compose ps` lists this project's containers and their status.
- `docker compose images` lists the images used by this project.

To follow only the API logs, run this in another terminal. The `-f` option
continues showing new log entries as they arrive:

```bash
docker compose logs -f api
```

Send `GET /health` in Swagger UI. The API output includes structured
application logs and Uvicorn access logs. The same output is available later
with `docker compose logs -f api`.

Press **Control+C** to stop the foreground services while keeping their
containers. `docker compose down` stops and removes the containers and network;
it keeps the database volume unless you add `-v`.

### 2. Compare middleware and access log entries

Set `LOG_LEVEL=DEBUG` in `.env`, then start the services in the background:

```bash
docker compose up -d
docker compose logs -f api
```

`-d` means detached mode: the command returns to the prompt while the services
continue running. Compose applies changed settings and recreates affected
containers as needed. The logs command follows only the API service.

Send `GET /health`. The middleware writes a debug start event and an info
completion event. Uvicorn writes a separate access record for the same
request. Example records:

```json
{"timestamp":"2026-11-28T16:20:30.120Z","level":"DEBUG","logger":"app.middleware.request_logging","event":"http_request_started","request_id":"demo-123","method":"GET"}
```

```json
{"timestamp":"2026-11-28T16:20:30.125Z","level":"INFO","logger":"app.middleware.request_logging","event":"http_request_completed","request_id":"demo-123","method":"GET","path":"/health","status_code":200,"duration_ms":2.31}
```

```json
{"timestamp":"2026-11-28T16:20:30.126Z","level":"INFO","logger":"uvicorn.access","event":"127.0.0.1:54321 - \"GET /health HTTP/1.1\" 200"}
```

The middleware record shows the request duration. The access record shows the
client address and HTTP request line, but no duration. The debug start event
appears only while `LOG_LEVEL=DEBUG` is enabled.

### 3. Run the API on the host and PostgreSQL in Docker

Set `LOG_DESTINATION=file` in `.env`. The sample `DATABASE_URL` uses
`localhost`, which lets the host-run API reach the Compose database. `down`
removes the full Compose setup; then `up -d postgres` starts only the database
in the background:

```bash
docker compose down
docker compose up -d postgres
```

Compose deliberately keeps the containerized API's output on the console. Run
the API on the host for this demonstration so it can use `LOG_DESTINATION=file`
from `.env`.

From the repository root, start the API on the host:

```bash
uv run uvicorn app.main:app --reload --log-config app/observability/uvicorn-logging.json
```

In another terminal, follow the application log file:

```bash
tail -f logs/project-task-api.log
```

The application, Uvicorn, and SQLAlchemy logs produced after startup go to the
file. Uvicorn's earliest startup messages still appear in the server terminal.
Stop the API with **Control+C** and PostgreSQL with
`docker compose stop postgres`. The `stop` command keeps the database
container, so `docker compose start postgres` can start that same container
again later.

### 4. Suppress SQLAlchemy SQL output

1. In `.env`, set `DATABASE_SQL_LOG_LEVEL=WARNING`.
2. Start PostgreSQL, which was stopped at the end of the previous demo:

   ```bash
   docker compose start postgres
   ```

3. Restart the API on the host using the command from the previous demo:

   ```bash
   uv run uvicorn app.main:app --reload --log-config app/observability/uvicorn-logging.json
   ```

4. In another terminal, follow `logs/project-task-api.log`. In Swagger UI,
   authorize with the member demo token and send a database request such as
   `GET /api/v1/projects`. Routine SQL statements should no longer appear.

To compare log levels, set `DATABASE_SQL_LOG_LEVEL=INFO` to see SQL statements
and bound parameter values, or `DEBUG` to also see result rows. Restart the API
after changing the setting.

## PostgreSQL data storage

Compose stores PostgreSQL data in the named volume `postgres_data`, mounted at
`/var/lib/postgresql` inside the database container. Docker manages the
volume's physical storage; on macOS and Windows it is kept inside Docker
Desktop's Linux VM, not in the project folder.

The data remains when you stop the containers, restart them, or run
`docker compose down`. It stays until the volume is explicitly deleted. Running
`docker compose down --volumes` removes the volume and its database data.

To delete the database data and start with a newly initialized volume, run:

```bash
docker compose down --volumes
docker compose up -d
```

**This permanently deletes all data in the Compose PostgreSQL database.** The
next `docker compose up -d` creates a new volume and initializes a fresh
database.

List volumes whose names contain `postgres_data`:

```bash
docker volume ls --filter name=postgres_data
```

With the default Compose project name, inspect it with:

```bash
docker volume inspect project-task-api_postgres_data
```

## PostgreSQL storage in production

Production database data is stored separately from the PostgreSQL container so
that replacing or redeploying the container does not erase the data. Common
approaches include:

- **Managed PostgreSQL:** A cloud database service operates PostgreSQL and its
  durable storage. The API connects to the database over the network, and the
  provider offers storage, backup, and recovery options.
- **PostgreSQL in Kubernetes:** A `PersistentVolumeClaim` requests durable
  storage for the database pod. The cluster connects that request to storage
  provided by its infrastructure, so the data can remain when the pod is
  replaced.

The local Compose volume demonstrates persistence during development. Production
storage is provisioned and managed separately according to the deployment
platform's backup, recovery, and availability requirements.
