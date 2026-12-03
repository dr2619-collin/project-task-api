# Docker and Deployment

This guide explains the local Docker Compose setup and high-level deployment concepts. The project demonstrates local containers; production deployment topics are conceptual.

## Docker and Compose basics

Before container workflows became common, teams often installed the
application, language runtime, libraries, and system packages separately on
each development and production server. Different operating systems and
package versions could make an application work on one machine but fail on
another.

The key Docker idea is to package the application with its user-space runtime
and dependencies into an **image**, then run that image as an isolated
**container**. The same image can be used in compatible development, test, and
production environments, reducing setup differences.

A VM includes a full guest operating system with its own kernel. A container
packages the application and its user-space files and libraries, while sharing
the host's operating-system kernel. Since containers do not each need a
separate guest OS and kernel, they are generally lighter than VMs. On macOS or
Windows, Docker Desktop provides a Linux virtual machine whose kernel runs
Linux containers.

```mermaid
flowchart TB
    subgraph VMs["Virtual machines"]
        direction TB
        subgraph VM1["VM 1"]
            A1["App A + libraries"] --> K1["Guest OS + kernel A"]
        end
        subgraph VM2["VM 2"]
            A2["App B + libraries"] --> K2["Guest OS + kernel B"]
        end
        K1 --> H["Hypervisor"]
        K2 --> H
        H --> HW1["Physical server"]
    end
    subgraph Containers["Containers"]
        direction TB
        C1["Container 1: App A + libraries"] --> K["Shared host OS kernel"]
        C2["Container 2: App B + libraries"] --> K
        K --> HW2["Physical server or virtual machine"]
    end
```

Each VM has its own guest OS and kernel. The two containers have separate
application files and libraries but use the same host kernel. Docker Engine
manages their lifecycle. Containers can also run inside a VM.

A `Dockerfile` describes how to build an image. Docker Compose reads
`compose.yaml` and starts related containers together, connecting them on a
private network and managing their settings, ports, and persistent volumes.
Start Docker Desktop before running Compose on macOS or Windows.

Before this module, students ran the API on the host and set up PostgreSQL
separately. The Compose setup keeps the API and database as separate services,
but runs each in its own container. The API code and its service layers do not
change; Compose changes how the processes are packaged and started.

| Piece | Responsibility |
|---|---|
| `Dockerfile` | Builds the API image with Python, locked dependencies, and application code. |
| `postgres:18` image | Supplies the PostgreSQL server in its own container. On first initialization, `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` configure its database and login. |
| `compose.yaml` | Defines the API and PostgreSQL services, their environment, ports, startup dependency, and database volume. |
| `.env` | Supplies values that Compose substitutes into `${...}` expressions. Compose passes selected values to the running containers; it does not copy `.env` into the image. |
| `.dockerignore` | Keeps `.env`, local environments, tests, logs, and other unneeded files out of the Docker build context. |

The services work together like this:

```mermaid
flowchart LR
    client[Browser or API client] -->|localhost:8000| api[API container]
    build[Dockerfile, app code, and uv.lock] -->|builds| apiImage[API image]
    apiImage --> api
    pgImage[postgres:18 image] --> db[PostgreSQL container]
    compose[docker compose up --build] --> api
    compose --> db
    env[Host .env file] -->|Compose variable substitution| compose
    api -->|postgres:5432 on Compose network| db
    db --> volume[(postgres_data volume)]
    client -. optional inspection on localhost:5432 .-> db
```

Compose uses the service name `postgres` as the database hostname from inside
the API container. The `DATABASE_URL` in `.env` is for running the API directly
on the host; Compose builds a container-specific URL using `postgres:5432`.
The host can reach the API on port `8000` and optionally inspect PostgreSQL on
port `5432`. A health check makes Compose wait for PostgreSQL to accept
connections before it starts the API. The named volume keeps database data
when containers stop and are removed.

Compose passes database settings to containers at runtime. The sample
credentials are for local development only, not production. The Compose
PostgreSQL service supports both the containerized API and the optional
workflow that runs the API on the host. Automated integration tests use
Testcontainers to create a separate temporary database, then remove it when
the test run finishes.

## Keep application code and environment settings separate

The API's business rules and application code should normally stay the same
between development, staging, and production. Values that depend on the
environment change, such as the database URL, log destination, and credentials.
Keeping those values outside the source code avoids rebuilding different
application logic for each environment and helps prevent configuration drift
that is difficult to reproduce.

For local work, `.env` supplies settings to Docker Compose or to the API when it
runs on the host. Keep `.env` out of Git; `.env.example` documents the needed
settings without containing private credentials. `.dockerignore` also excludes
`.env` from the Docker build context, but that does not replace Git's ignore
rules. Production platforms usually provide settings and secrets at runtime,
often through a managed secret store. Do not put production passwords or API
keys in an image or source repository.

## From a local image to a production service

A production release commonly follows this path:

1. Build the application image from the code and Dockerfile.
2. Run automated checks, including API contract or conformance checks, against
   the application or image.
3. Publish the versioned image to a container registry.
4. Production infrastructure pulls that image and starts containers with
   environment-specific settings and secrets.

The image packages the application and its dependencies. The deployment
environment supplies the database address, credentials, and other settings, so
the same image can move through test, staging, and production. Docker Compose
shows the local two-container setup in this project; a production platform can
use its own deployment and secret-management tools instead.

## Production request routing

In this project, Uvicorn runs the FastAPI application. A production deployment
may add a process manager such as Gunicorn to manage application worker
processes.

A **reverse proxy** receives client requests and forwards them to an application
server. It can handle HTTPS, route requests to the right service, enforce
request limits, or distribute traffic across instances. An **API gateway** is
an API-focused entry point that usually also proxies requests, with additional
API management features such as authentication policies, rate limits, quotas,
request validation, and usage tracking. Available features depend on the
gateway product. [NGINX reverse proxy and load balancing](https://nginx.org/en/docs/http/load_balancing.html)
and [API Gateway features](https://docs.aws.amazon.com/apigateway/latest/developerguide/choose-your-api.html)
provide examples.

### Reverse proxy or load balancer

The proxy receives the public request and forwards it to an application server.
When several application instances are available, it can distribute requests
among them.

```mermaid
flowchart LR
    Client[API client] --> Proxy[Reverse proxy or load balancer]
    Proxy --> Workers[Application server workers]
    Workers --> API[FastAPI application]
```

### API gateway

An API gateway can be the public entry point and apply API policies before
forwarding the request to the application.

```mermaid
flowchart LR
    Client[API client] --> Gateway[API gateway<br/>Authentication policies<br/>Rate limits and quotas<br/>Routing and validation]
    Gateway --> Workers[Application server workers]
    Workers --> API[FastAPI application]
```

Production systems may use one or both:

- **Reverse proxy or load balancer only:** a straightforward way to route
  traffic to one or more application servers.
- **API gateway only:** the gateway is the public API entry point and forwards
  requests to the application.
- **Both:** a gateway applies API policies at the edge, then forwards requests
  through an internal load balancer or reverse proxy. Larger systems may use
  this arrangement when they need both layers.

For example, a larger system may put a gateway at the public edge and use an
internal reverse proxy to distribute requests to application workers:

```mermaid
flowchart LR
    Client[API client] --> Gateway[Public API gateway]
    Gateway --> Proxy[Internal reverse proxy or load balancer]
    Proxy --> Workers[Application server workers]
    Workers --> API[FastAPI application]
```

An API gateway can centralize some access policies, but the application still
needs to enforce its business and resource-level authorization rules. A gateway
does not automatically replace authorization inside the API.

The right arrangement depends on the system; using both is not mandatory. Each
additional layer brings configuration and operational work. This project does
not configure a production server, reverse proxy, or API gateway.

## Staging and deployment checks

A staging environment is a pre-production environment configured to behave as
much like production as practical. Teams deploy a candidate there and run
automated tests, including API conformance checks, before promoting the release
to production. Similar configuration and infrastructure help expose problems
that local development may not reveal. Staging reduces deployment risk but does
not replace automated tests or guarantee that production will never fail.

For logging concepts and implementation, see [Observability and
Monitoring](observability-and-monitoring.md). For the local commands, see
[Logging and Docker Demonstrations](observability-and-docker-demos.md).
