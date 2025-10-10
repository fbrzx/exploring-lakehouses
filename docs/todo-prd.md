# Dockerized Monorepo CRUD TODO Application

## Objective
Build a **simple CRUD TODO application** in a **monorepo**, fully containerized with Docker, orchestrated via a single `docker-compose.yml` and `Makefile`.  
The project must follow modern best practices for naming, testing, configuration, and modularization.  
It must be designed for **local-first** execution with **cloud deployment readiness**.

---

## Architecture Overview
**Monorepo structure:**
```
/
├── docker-compose.yml
├── Makefile
├── schemas/
│   └── todo.schema.json
├── frontend/
│   └── React app
├── api/
│   └── FastAPI or Flask-based service
├── spark/
│   ├── Dockerfile
│   └── spark-config/
├── notebooks/
│   ├── Dockerfile
│   └── notebooks/
└── tests/
```

---

## Components

### 1. Frontend
**Tech:** React + TypeScript (bundled with Vite)
**Functionality:**
- CRUD operations on TODO items.
- Communicate with API through REST endpoints.
- Derive form UX (validation, helper copy, defaults) from the shared JSON schema wherever possible so new schema revisions propagate automatically.
**Build:** Containerized, served via `nginx` or `vite preview` in production mode.
- Styling should rely on CSS custom properties to provide a polished default theme that is simple to reskin.
**Testing:** Jest + React Testing Library (≥80% coverage).

---

### 2. API
**Tech:** FastAPI (preferred) or Flask + Pydantic.  
**Endpoints:**
- `/todos` (GET, POST)
- `/todos/{id}` (GET, PUT, DELETE)  
**Docs:** Auto-generated OpenAPI (Swagger UI) at `/docs`.  
**Schemas:**
- Imports shared JSON schemas from `./schemas`.
- Keep request/response wrappers separate from the schemas.
- Expose schema metadata to clients (e.g., via `/schemas/todo`) so downstream experiences share a single source of truth.
**Storage:**
- Interacts with Spark cluster for persistent storage.  
- Runtime dependency: API container must ship with OpenJDK 17 (headless) so PySpark can start the Java gateway when connecting to Spark.
- Keep PySpark version aligned with the Spark cluster images (e.g., Spark 3.5.1 ↔ PySpark 3.5.1) to avoid Java serialization mismatches.
- Align Python minor versions between the API (driver) and Spark containers (workers); today both run Python 3.10 to keep PySpark happy.
**Testing:**
- Pytest + coverage (≥80% on custom logic).
- Provide an integration test that exercises create/read/update/delete against the running API to validate container provisioning and clean-up (a FastAPI client smoke test lives in `api/tests/test_api.py`; extend it for end-to-end verification as Spark integration solidifies).
**Config:**
- Use `.env` and Pydantic `BaseSettings` for configuration.
- Local by default, environment variables for cloud overrides.
- Prefer single-step code generation where possible (e.g., regenerate Pydantic models or TypeScript types from shared schemas) to keep API contracts in sync with minimal manual editing.

---

### 3. Spark Cluster
**Purpose:** Handle TODO storage and analytics.  
**Storage Path:** Mounted local folder `~/.img-data/lakehouse`.  
**Format:** Delta Lake (preferred) or Parquet for OLTP + OLAP flexibility.  
**Containers:**
- Spark Master  
- Spark Worker(s)  
**Access:**
- Expose Spark UI ports.  
- API communicates through Spark REST or PySpark client.

---

### 4. Jupyter Notebooks
**Purpose:** Administrative and analytical tasks.  
**Image:** JupyterLab + PySpark + necessary libraries.  
**Mounts:**
- Access `~/.img-data/lakehouse` for data inspection.  
**Config:**
- Token authentication disabled for local development.  
- Environment variables support for secure deployment.

---

## Shared Schemas
**Folder:** `./schemas`  
**Format:** JSON Schema (Draft 7+)  
**Example:** `todo.schema.json`
```json
{
  "$id": "todo.schema.json",
  "type": "object",
  "properties": {
    "id": {"type": "string"},
    "title": {"type": "string"},
    "completed": {"type": "boolean"},
    "created_at": {"type": "string", "format": "date-time"}
  },
  "required": ["id", "title", "completed"]
}
```

---

## Dockerization

### `docker-compose.yml`
**Services:**
- `frontend`
- `api`
- `spark-master`
- `spark-worker`
- `jupyter`  
**All share a common network and environment variables.**

---

### `Makefile`
```makefile
up:
	docker-compose up -d

down:
	docker-compose down

build:
	docker-compose build

test:
	docker-compose run api pytest --cov=.

logs:
	docker-compose logs -f
```

---

## Testing and Quality
- Unit tests: ≥80% coverage on all custom logic.
- CI pipeline ready (GitHub Actions or similar).
- Static analysis:
  - Python: `flake8`, `black`, `mypy`
  - JS/TS: `eslint`, `prettier`
- Linting checks included in `make test`.

---

## Deployment Readiness
- `.env` templates and Docker-based configuration enable deployment on AWS ECS, GCP, or Azure.
- Mount paths and ports abstracted with environment variables.
- No local secrets committed.

---

## Deliverables
- Fully functional CRUD TODO app.
- All components dockerized.
- One-click start via `make up`.
- Tests covering >80% custom code.
- Self-documenting API via Swagger.
- Persisted TODO data in Spark Delta Lake.
- Jupyter interface for admin and analytics.
- End-to-end CRUD integration test validating container orchestration.
