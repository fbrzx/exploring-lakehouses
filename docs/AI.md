# AI Architecture & Engineering Standards

## Objective
Provide a modular, containerized foundation for data-centric applications that expose REST and GraphQL interfaces backed by Spark storage. The platform emphasises local-first developer experience while remaining production-ready.

---

## Architecture Overview
```
/
├── docker-compose.yml
├── Makefile
├── schemas/
├── frontend/
├── api/
├── spark/
├── notebooks/
└── docs/
```

- **Monorepo** with shared tooling and linting.
- **Docker Compose** orchestrates web, API, Spark, and notebook services.
- **Shared JSON Schemas** drive validation and contract generation across clients.

---

## Core Components

### Frontend
- React + TypeScript (Vite build).
- Consumes REST/GraphQL APIs derived from shared schemas.
- Utilises CSS custom properties for theming.
- Testing: Jest + React Testing Library with ≥80 % coverage.

### API
- FastAPI with Pydantic v2.
- Exposes feature modules (e.g., TODO, Customer) via REST and GraphQL.
- Validates payloads against JSON Schema using `Draft7Validator`.
- Configuration via Pydantic `BaseSettings`, `.env`, and environment overrides.
- Environment variables use the `APP_` prefix (e.g., `APP_SPARK_MASTER`, `APP_TODO_DATA_PATH`, `APP_CUSTOMER_DATA_PATH`) alongside feature-specific overrides such as `TODO_STORAGE_BACKEND`.
- Testing: Pytest + coverage + linting (`black`, `flake8`, `mypy`).

### Spark Cluster
- Persists feature datasets in Parquet/Delta under `~/.img-data/lakehouse`.
- Separate master and worker containers; API connects via PySpark.
- Ensure Python and Spark versions remain aligned across containers.

### Notebooks
- JupyterLab image with PySpark for analytics and administrative workflows.
- Shares the lakehouse volume for data inspection.

---

## Dockerization & Tooling
- `docker-compose.yml` defines all services on a common network with shared volumes.
- `Makefile` provides `up`, `down`, `build`, `test`, `seed`, and `logs` targets.
- Containers ship with OpenJDK 17 to satisfy PySpark dependencies.
- Prefer immutable images; rely on mounted volumes for persisted data only.

---

## Testing & Quality
- Unit and integration tests target ≥80 % coverage on bespoke logic.
- `make test` runs API and frontend suites plus linting.
- Adopt CI (e.g., GitHub Actions) mirroring local commands.
- Snapshot key REST/GraphQL flows to detect schema drift early.

---

## Development Workflow Guidelines
- **Iterative refactors:** update one subsystem at a time (models → storage → transport) and gate with focused unit tests before layering integrations.
- **Granular testing:** add small suites for converters, seeders, storage adapters; run quickly via `docker compose run --rm api pytest app/tests/unit`.
- **Contract guards:** keep lightweight integration tests for REST and GraphQL happy paths to surface breaking changes immediately.
- **Experimental sandboxes:** use temporary scripts or notebooks for prototyping transformations, removing them once ideas graduate into modules.
- **Living documentation:** record configuration assumptions (env vars, schema invariants, adapter constraints) in feature PRDs or lightweight ADRs.

---

## Deployment Readiness
- `.env` templates document configurable parameters for cloud targets (ECS, GCP, Azure).
- Ports, mount paths, and secrets externalised via environment variables.
- Images remain stateless aside from the mounted lakehouse volume.

---

## Deliverables
- Feature-composable API with REST and GraphQL access.
- Dockerised services orchestrated via `make up`.
- Schemas published through API endpoints for client consumption.
- Persisted datasets in Spark-compatible storage.
- Notebook interface for analytics and operations.
