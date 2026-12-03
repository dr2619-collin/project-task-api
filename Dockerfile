# Use the uv image as a temporary source for the uv package manager.
FROM ghcr.io/astral-sh/uv:0.13.6 AS uv
# Build the final application image on Python's slim runtime image.
FROM python:3.13-slim

# Copy uv from the temporary stage so it can install dependencies in this image.
COPY --from=uv /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    PYTHONUNBUFFERED=1

# Copy dependency metadata; the local .venv is excluded by .dockerignore.
COPY pyproject.toml uv.lock ./
# Install locked production dependencies into this image's virtual environment.
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app

# Use a non-root account for the application process.
RUN groupadd --system app \
    && useradd --system --gid app --create-home app \
    && mkdir -p /app/logs \
    && chown app:app /app/logs
# Run the API as the non-root account created above.
USER app

# Use executables installed in the project's virtual environment.
ENV PATH="/app/.venv/bin:$PATH"

# Document the port the API listens on; Compose publishes it to the host.
EXPOSE 8000

# Start the FastAPI application with Uvicorn when the container runs.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-config", "app/observability/uvicorn-logging.json"]
