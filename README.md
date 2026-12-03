# Project and Task Management API

The Project and Task Management API organizes work into Projects and Tasks. Users can create, view, replace, and delete both resources, and each Task belongs to one Project. This repository is the cumulative course demonstration for SDEV 3310; every module branch builds on the previous one.

## Module 12 scope

Module 12 adds configurable structured HTTP request logs and a Docker Compose
setup that runs the API with PostgreSQL. Logs include a request ID, route
path, status code, and duration; completion events omit credentials and
request bodies. Students can choose a log level and, for a local API run, send
logs to the console or a rotating file. The containerized API writes logs to
the console so Docker can collect them. See [Observability and
Monitoring](docs/observability-and-monitoring.md) for logging and monitoring
concepts, [Docker and Deployment](docs/docker-and-deployment.md) for containers
and production deployment concepts, and [Logging and Docker
Demonstrations](docs/observability-and-docker-demos.md) for the
hands-on scenarios.

The application retains the Module 05 persistence architecture:

- **Routers** handle HTTP requests and responses.
- **Services** contain business rules and coordinate operations.
- **Repositories** perform database operations.
- **ORM models** map Python classes to PostgreSQL tables.
- **Pydantic schemas** validate API request and response data.

The application uses SQLAlchemy 2.x as its ORM and Psycopg as the PostgreSQL driver. Projects and Tasks remain available after the API restarts.

The service layer has database-backed and in-memory implementations behind the same service contracts. PostgreSQL is the default; set `STORAGE_BACKEND=memory` in `.env` to run the application with process-local lists instead.

See [Software Development Principles and Practices](docs/software-development-principles.md) for the development practices demonstrated by the current module.

## Setup

Follow the setup guide for your operating system:

- [Windows setup](docs/windows-setup.md)
- [macOS setup](docs/macos-setup.md)

The setup guide includes the project clone step. If you already cloned the
repository, skip that step and continue with the remaining setup.

## Clone the project (skip if already done)

If you did not clone the repository from the setup guide, run these commands in
your terminal:

```text
git clone https://github.com/dr2619-collin/project-task-api.git
cd project-task-api
git switch module-12
```

## Install dependencies

The Docker image installs the API's dependencies during its build. From the
repository root, install the project environment when you need to run tests or
run the API directly on your computer:

```bash
uv sync
```

If the required Python version is unavailable, `uv sync` downloads it. It also creates the virtual environment and installs the dependencies recorded in `uv.lock`.

## Run the API and PostgreSQL

Docker Desktop must be running. From the repository root, copy the sample
Compose settings and start the application. Compose reads `.env` for variable
substitution in `compose.yaml` and passes selected values to the containers;
it does not copy `.env` into the API image.

```bash
cp .env.example .env
docker compose up --build
```

Compose builds the API image, starts PostgreSQL, waits for its health check,
and then starts the API. Open `http://localhost:8000/docs` to use the API.
The Compose file passes the configured storage backend, database SQL log level,
application log level, and demo-token settings into the API container. It sets
the container's database URL to use `postgres:5432`; the `localhost:5432` URL
in `.env.example` is for running the API directly on the host.

### How the database is created

There is no longer a manual database setup command. On its first start with an
empty data volume, the PostgreSQL image uses `POSTGRES_DB`, `POSTGRES_USER`,
and `POSTGRES_PASSWORD` from `.env` to create the `project_task` database and
its login account. The named volume retains the database when containers stop,
so this initialization does not run again over existing data.
Changing these values later does not replace the database or update its
existing login account.

After PostgreSQL passes its health check, Compose starts the API. During API
startup, SQLAlchemy's `Base.metadata.create_all()` creates the missing
`projects` and `tasks` tables from the ORM models. It does not alter an
existing table when a model changes; schema changes later in development should
use database migrations.

Inside the Compose network, the API connects to PostgreSQL by the service name
`postgres` on port `5432`. Tools running on your computer connect through
`localhost:5432`.

To inspect the tables from the repository root:

```bash
docker compose exec postgres psql -U postgres -d project_task -c '\dt'
```

The tables appear under the `public` schema. You can also connect with pgAdmin
4 if you have it installed:

- Host: `localhost`
- Port: `5432`
- Username: `postgres`
- Password: `postgres`
- Database: `project_task`

Then open **Schemas → public → Tables**.

The database credentials in `.env.example` are for local course use only. Do
not reuse them in production; production credentials should be securely
managed, for example in a secret manager. Do not commit `.env`; it is excluded
by `.gitignore`.

For more on sessions, transactions, and database connections, see [Database
Sessions and Connection Pooling](docs/database-sessions-and-connection-pooling.md).

### View logs and stop the services

The API container writes JSON logs to its console. In another terminal, follow
them with:

```bash
docker compose logs -f api
```

`LOG_LEVEL` in `.env` controls the container's log threshold. Stop the services
with **Control+C** or run `docker compose down` from another terminal. The
named PostgreSQL volume remains after `docker compose down`, so the data is
available the next time you start the services. Automated integration tests
use a separate temporary Testcontainers database.

## Run the API on your computer with Compose PostgreSQL

If you want to run the Python API outside Docker while keeping PostgreSQL in a
container, start only the PostgreSQL service and run Uvicorn on your computer.
Docker Desktop must be running. If you have not created `.env` yet, copy the
sample file first; Compose uses its `POSTGRES_*` values to initialize the
database, and the API uses its `DATABASE_URL` with `localhost` to connect from
your computer.

```bash
cp .env.example .env
docker compose up -d postgres
```

If `.env` already exists, skip the copy command. From the repository root, run
the API:

```bash
uv run uvicorn app.main:app --reload --log-config app/observability/uvicorn-logging.json
```

Open `http://localhost:8000/docs`. Stop the API with **Control+C**. Stop the
PostgreSQL container with `docker compose stop postgres`; its data remains in
the named volume for the next start.

## Run automated tests

If Docker Desktop is not installed and running, follow the Docker Desktop setup instructions for your operating system: [Windows](docs/windows-setup.md#5-install-docker-desktop) or [macOS](docs/macos-setup.md#5-install-docker-desktop).

The test suite has three complementary levels:

- **Unit tests** isolate business rules; some use mocked database collaborators, and others use the in-memory services. They do not use HTTP or PostgreSQL.
- **Database integration tests** use `TestClient` to send requests through the API and use a temporary PostgreSQL database. Memory router integration tests use the same application boundary without PostgreSQL.
- **Conformance tests** check the generated OpenAPI contract, representative client-visible responses, and invalid requests.

Before running integration or conformance tests, start Docker Desktop. Testcontainers uses Docker Desktop to start a disposable PostgreSQL container automatically. The container is created for the pytest session and removed when the test run finishes. It is separate from the Compose `project_task` development database.

Run all tests from the repository root:

```bash
uv run pytest
```

The first run may take longer while Docker downloads the PostgreSQL image. Test data is reset before each integration test, so one test does not affect another.

```text
pytest
  -> Testcontainers starts temporary PostgreSQL
  -> TestClient sends API requests
  -> pytest checks the responses
  -> Testcontainers removes PostgreSQL
```

Run only unit tests:

```bash
uv run pytest tests/unit
```

Run only API router integration tests:

```bash
uv run pytest tests/integration/routers
```

Run only conformance tests:

```bash
uv run pytest tests/conformance
```

The router tests use two application configurations:

- the `database_client` fixture exercises the database-backed services with
  temporary PostgreSQL;
- the `memory_client` fixture exercises the same routers with the in-memory
  services and does not require Docker.

Run only the in-memory router tests:

```bash
uv run pytest tests/integration/routers/memory
```

Run one repository integration test file:

```bash
uv run pytest tests/integration/repositories/test_projects.py
```

Choose the smallest test level that gives meaningful confidence. Use
integration tests when correctness depends on framework, ORM, or database
behavior.

For detailed test implementation information, see [Unit and Integration Testing](docs/testing-unit-integration.md) and [Conformance and Contract Testing](docs/testing-conformance-contract.md).

The authentication and authorization implementation, role policy, and security-test coverage are explained in [Authentication and Authorization](docs/authentication-and-authorization.md).

For the sync-versus-async I/O demonstration, see [Async I/O](docs/async-io.md).

For error formatting and API migration, see [Error Handling and API Evolution](docs/error-handling-and-api-evolution.md).

## Explore the API

- `http://localhost:8000/docs` — Swagger UI for exploring and calling endpoints
- `http://localhost:8000/redoc` — ReDoc for reading reference documentation
- `http://localhost:8000/openapi.json` — the machine-readable OpenAPI document

### Authorize in Swagger UI

Open `http://localhost:8000/docs`, select **Authorize**, and enter a course-demo token. Swagger UI adds the `Authorization: Bearer ...` header to protected requests.

- `member-demo-token` can use the protected `GET` endpoints.
- `admin-demo-token` can use all protected `GET`, `POST`, `PUT`, and `DELETE` endpoints.

Requests without a valid token receive `401 Unauthorized`. A valid member token on a write endpoint receives `403 Forbidden`.

| Method | URL | Operation | Successful status |
|---|---|---|---|
| `GET` | `/api/v1/projects` | List Projects | `200 OK` |
| `GET` | `/api/v1/projects/{project_id}` | Get one Project | `200 OK` |
| `POST` | `/api/v1/projects` | Create a Project | `201 Created` |
| `PUT` | `/api/v1/projects/{project_id}` | Replace a Project | `200 OK` |
| `DELETE` | `/api/v1/projects/{project_id}` | Delete a Project | `204 No Content` |
| `GET` | `/api/v1/projects/{project_id}/tasks` | List one Project's Tasks | `200 OK` |
| `GET` | `/api/v1/tasks` | List Tasks | `200 OK` |
| `GET` | `/api/v1/tasks/{task_id}` | Get one Task | `200 OK` |
| `POST` | `/api/v1/tasks` | Create a Task | `201 Created` |
| `PUT` | `/api/v1/tasks/{task_id}` | Replace a Task | `200 OK` |
| `DELETE` | `/api/v1/tasks/{task_id}` | Delete a Task | `204 No Content` |

The public WebSocket endpoint `ws://localhost:8000/ws/messages` is not an
OpenAPI operation and therefore does not appear in Swagger UI. Use Postman or
the browser-console example in [WebSockets and Streaming](docs/websockets-and-streaming.md).

Create a Project before creating its Tasks:

```json
{
  "name": "Demo Project",
  "description": "Practice layered database persistence"
}
```

Then use the returned Project ID in a Task request:

```json
{
  "title": "Add persistence",
  "description": "Store projects and tasks in PostgreSQL",
  "completed": false,
  "project_id": 1
}
```

The service layer verifies cross-resource rules. A Task cannot reference a nonexistent Project, and a Project cannot be deleted while it still has Tasks. These cases return `404 Not Found` and `409 Conflict`, respectively.

## Request flow

```text
HTTP request
    ↓
Authentication  validates the Bearer token and identifies its role
    ↓
Authorization   permits the action for that role or returns 403
    ↓
Router         HTTP details and Pydantic schemas
    ↓
Service        business rules and transaction decisions
    ↓
Repository     SQLAlchemy queries and persistence operations
    ↓
PostgreSQL     durable Projects and Tasks
```

Repositories call `flush()` so SQLAlchemy sends changes to the current transaction. Each database service operation creates a Session with the application-wide session factory. Read operations use the Session as a context manager, while write operations use `with self._session_factory.begin() as session:` in the service layer. That context manager commits on success and rolls back on an error, keeping transaction decisions with the use case instead of the HTTP or database layer.

```mermaid
classDiagram
    class ProjectService {
        <<abstract>>
        +list_projects()
        +get_project(project_id)
        +create_project(data)
        +replace_project(project_id, data)
        +delete_project(project_id)
        +list_project_tasks(project_id)
    }
    class DatabaseProjectService
    class InMemoryProjectService
    class ProjectRepository
    class TaskRepository
    ProjectService <|-- DatabaseProjectService
    ProjectService <|-- InMemoryProjectService
    DatabaseProjectService --> ProjectRepository : uses

    class TaskService {
        <<abstract>>
        +list_tasks()
        +get_task(task_id)
        +create_task(data)
        +replace_task(task_id, data)
        +delete_task(task_id)
    }
    class DatabaseTaskService
    class InMemoryTaskService
    TaskService <|-- DatabaseTaskService
    TaskService <|-- InMemoryTaskService
    DatabaseTaskService --> TaskRepository : uses

    class ProjectsRouter
    class TasksRouter
    ProjectsRouter *-- ProjectService : injected dependency
    TasksRouter *-- TaskService : injected dependency
```

The routers are composed with the service contracts through dependency injection. They do not construct a database or in-memory service directly. Application startup selects the concrete implementation, while each router continues to call the same parent contract.

![Request flow through the application layers](docs/sequence-diagram.png)

## Project structure

```text
project-task-api/
├── app/
│   ├── auth/
│   │   ├── dependencies.py
│   │   └── users.py
│   ├── database/
│   │   └── session.py
│   ├── error_handlers.py
│   ├── config.py
│   ├── dependencies.py
│   ├── middleware/
│   │   └── request_logging.py
│   ├── models/
│   │   ├── base.py
│   │   ├── project.py
│   │   └── task.py
│   ├── repositories/
│   │   ├── projects.py
│   │   └── tasks.py
│   ├── routers/
│   │   ├── async_demo.py
│   │   ├── projects.py
│   │   ├── realtime.py
│   │   └── tasks.py
│   ├── realtime/
│   │   ├── __init__.py
│   │   └── connection_manager.py
│   ├── observability/
│   │   ├── __init__.py
│   │   └── logging_config.py
│   ├── schemas/
│   │   ├── async_demo.py
│   │   ├── problem_details.py
│   │   ├── projects.py
│   │   └── tasks.py
│   ├── services/
│   │   ├── async_demo.py
│   │   ├── in_memory_store.py
│   │   ├── projects/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── database.py
│   │   │   └── in_memory.py
│   │   └── tasks/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── database.py
│   │       └── in_memory.py
│   ├── exceptions.py
│   └── main.py
├── .dockerignore
├── compose.yaml
├── Dockerfile
├── .env.example
├── pyproject.toml
├── scripts/
│   └── load/
│       └── async-demo.js
├── tests/
│   ├── conftest.py
│   ├── conformance/
│   │   ├── test_authentication_authorization_contract.py
│   │   ├── test_negative_requests.py
│   │   └── test_openapi_contract.py
│   ├── integration/
│   │   ├── test_error_handling_and_api_evolution.py
│   │   ├── test_request_logging.py
│   │   ├── test_websockets_and_streaming.py
│   │   ├── repositories/
│   │   └── routers/
│   │       ├── database/
│   │       │   ├── test_projects.py
│   │       │   └── test_tasks.py
│   │       └── memory/
│   │           ├── test_projects.py
│   │           └── test_tasks.py
│   └── unit/
│       ├── observability/
│       │   └── test_logging_config.py
│       ├── auth/
│       ├── schemas/
│       └── services/
│           ├── projects/
│           └── tasks/
└── README.md
```

This is a layer-first organization, which makes each responsibility visible while students are learning the architecture.
