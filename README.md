# Exploring Lakehouses

A full-stack playground for dual-feature lakehouse workloads. The stack demonstrates how a FastAPI + Spark backend and Vite/React frontend can share JSON-schema contracts to power both TODO task management and rich customer onboarding flows.

## Architecture at a Glance

```text
/
├── api/         FastAPI service exposing REST + GraphQL for todos & customers
├── frontend/    React + Vite dashboard with feature navigation
├── spark/       Spark master/worker images used by the API for persistence
├── notebooks/   JupyterLab image for analytics and admin tasks
├── schemas/     Shared JSON schemas keeping domains in sync
├── docs/        Architecture & feature briefs (see docs/main.md)
├── docker-compose.yml
└── Makefile
```

For a deeper architecture tour (including configuration standards, testing expectations, and workflow guidelines) read **[docs/main.md](docs/main.md)**.

## Getting Started

1. **Install prerequisites**
   - Docker & Docker Compose
   - Node.js 18+ and npm (for local frontend work)
   - Python 3.11+ if you plan to run API tooling outside the containers

2. **Bootstrap dependencies**

   ```bash
   # optional: install frontend deps for local dev/test
   cd frontend
   npm install
   cd ..
   ```

3. **Launch the stack**

   ```bash
   make build     # (optional) pre-build all service images
   make up        # builds as needed and starts API, Spark, frontend, notebooks
   make logs      # tail combined service logs
   ```

4. **Visit the apps**
   - Frontend: http://localhost:3000 (renders TODO & Customer dashboards)
   - API docs: http://localhost:8000/docs (FastAPI Swagger UI)
   - GraphQL: http://localhost:8000/graphql
   - Spark UI: http://localhost:8080 (master), http://localhost:8081 (worker)

5. **Seed synthetic data**

   ```bash
   make seed      # populates customer profiles via the API seeder
   ```

6. **Run tests & linting**

   ```bash
   make test      # API pytest + coverage + lint checks, frontend vitest (dockerised with rebuild)
   make lint      # dockerised lint pass (black, flake8, mypy, eslint)
   make format    # apply black + frontend formatting inside containers
   docker-compose run --rm frontend npm test  # run frontend unit tests locally if desired
   ```

7. **Tear down & cleanup**

   ```bash
   make down          # stop services
   make clean-data    # remove persisted todos/customers from ~/.img-data/lakehouse
   ```

## Feature Highlights

- **TODOs**: classic task CRUD backed by Spark Parquet; JSON-schema-driven form UX.
- **Customers**: expansive profile model with marketing consents, security posture, and metadata, available via REST & GraphQL.
- **Contracts everywhere**: REST, GraphQL, and the React UI all consume the same schemas under `schemas/`.
- **Testing**: FastAPI integration tests cover both domains; the React app uses Vitest + React Testing Library.

Happy lakehouse exploring!
