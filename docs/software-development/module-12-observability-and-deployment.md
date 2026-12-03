# Module 12 — Observability and Deployment

Module 12 demonstrates structured logging and a local Docker Compose deployment. The principles apply across languages, frameworks, and hosting platforms. Metrics, tracing, alerting, and production deployment are discussed at a high level; they are not implemented by this project.

## Observability and Monitoring

### Choose signals for the questions they answer

- **Logs** record individual events, such as a request completing or an error
  occurring.
- **Metrics** summarize measurements over time, such as request rate, error
  rate, latency percentiles, or CPU and memory use.
- **Traces** show the path and timing of one request across application
  components and dependencies.
- **Alerts** notify people when monitored signals cross meaningful thresholds.

Use the signals together. A log can explain one failed request; a metric can
show whether failures are increasing; a trace can help locate which part of one
slow request took the most time.

### Distinguish application behavior from system health

Application logs describe events inside the software. System monitoring tracks
the environment the software depends on, such as container and host resources,
database availability, and connection-pool use. A healthy-looking application
log does not prove that the host or a dependency has enough capacity.

An individual request-duration log is useful for investigating that request.
Aggregated latency metrics reveal trends across many requests. Do not treat a
stream of logs as a substitute for metrics, dashboards, or alerting.

### Make health checks match their purpose

- A **liveness check** indicates whether a process should continue running.
- A **readiness check** indicates whether a service is prepared to handle work,
  including whether required dependencies are available.
- Keep public health responses safe and concise. Report an unavailable state
  without returning credentials, stack traces, or detailed internal failures.

Be precise about what each check verifies. Module 12's API `/health` route only
confirms that the API process responds; it does not check PostgreSQL. The
Compose health check tests PostgreSQL separately so Compose can wait for the
database before starting the API.

### Record useful context without exposing sensitive data

Use a consistent, machine-readable format and stable field names so log records
can be searched and compared. Include the context needed to investigate an
event, such as the operation, outcome, and duration, while excluding passwords,
tokens, and sensitive request bodies. Choose log levels so routine activity
does not hide warnings and failures.

### Make alerts actionable

Alert on a condition that needs attention, not on every individual event.
Choose thresholds that indicate user impact or an approaching resource limit,
and make sure someone knows what response to take. A dashboard or alert is only
useful when its signal is understood and tied to an operational action.

Module 12 implements structured application logging and live log viewing. It
does not implement metrics collection, tracing, dashboards, or alerting. For
the concrete setup, see [Observability and Monitoring](../observability-and-monitoring.md)
and [Logging and Docker Demonstrations](../observability-and-docker-demos.md).

## Containerized Deployment

### Keep application logic separate from environment configuration

Keep business rules consistent across development, staging, and production.
Supply environment-specific values—such as database addresses, logging
settings, and credentials—through configuration rather than changing
application code for each environment.

- Validate configuration when the application starts so invalid settings fail
  early.
- Keep local `.env` files out of source control. Commit an example file with
  safe placeholder values to show which settings are required.
- Supply production secrets through a managed secret store or the deployment
  platform. Do not place real credentials in source code or container images.

### Build once and promote the same image

Build a versioned image containing the application and its runtime dependencies.
Run automated checks, publish the image to a registry, and promote that same
artifact through test, staging, and production. Inject each environment's
configuration and secrets when the deployment starts the container.

This reduces differences in application files between environments. It does
not make the environments identical: network rules, permissions, data, resource
limits, and configuration still need deliberate management.

### Keep infrastructure and application responsibilities clear

Deployment infrastructure can route traffic, terminate HTTPS, distribute
requests, and enforce shared edge policies. An API gateway or reverse proxy can
help with those responsibilities, but application services must still enforce
business rules and resource-level authorization. Do not rely on infrastructure
routing as the only place that protects application data.

The deployment platform also affects capacity. Worker processes, container
replicas, database connections, and CPU or memory limits are separate resource
constraints. Scale and monitor the constrained component rather than assuming
that adding application workers automatically increases database capacity.

### Test in a production-like staging environment

Run automated checks before deployment, including unit, integration, and API
contract tests where they provide useful coverage. A staging environment should
use production-like configuration and infrastructure so teams can catch
environment-specific problems before a change reaches users.

Staging and automated checks reduce risk; they do not guarantee a failure-free
release. Keep deployment steps repeatable and plan how to respond if a release
causes problems.

Module 12 demonstrates Docker Compose locally and discusses production
deployment concepts without implementing a cloud deployment pipeline. For
details, see [Docker and Deployment](../docker-and-deployment.md) and
[Logging and Docker Demonstrations](../observability-and-docker-demos.md).
