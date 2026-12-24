# Python API — Task REST API (FastAPI + SQLite)

A compact, production-shaped task management REST API written in **Python 3.12** with **FastAPI** and **SQLite** (standard library `sqlite3`, no ORM). It ships with bearer-token auth, Pydantic validation, filtering/pagination, statistics, OpenAPI docs, Docker support and a pytest suite.

## Features

- Full CRUD for tasks: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`
- Fields: `title`, `description`, `status` (`todo` / `doing` / `done`), `priority` (`low` / `medium` / `high`), `due_date`, `created_at`, `updated_at`
- Bearer-token auth (`Authorization: Bearer <token>`) checked in constant time; `/health` stays public
- List filters: `status`, `priority`, full-text `q` search (LIKE wildcards escaped), `limit`/`offset` pagination with `total`
- Stats endpoint: totals by status and priority, plus overdue count
- Validation via Pydantic v2 (length limits, enums, date parsing, no null for required fields on PATCH)
- Interactive Swagger UI at `/docs` and ReDoc at `/redoc`
- Layered layout: `routers/` → `crud.py` → `database.py`

## Endpoints

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| GET | `/health` | – | Service status and version |
| GET | `/api/tasks` | Bearer | List tasks (`?status=&priority=&q=&limit=&offset=`) |
| POST | `/api/tasks` | Bearer | Create a task (`201`) |
| GET | `/api/tasks/stats` | Bearer | Counts by status/priority + overdue |
| GET | `/api/tasks/{id}` | Bearer | Get one task |
| PUT | `/api/tasks/{id}` | Bearer | Replace a task (missing optional fields reset to defaults) |
| PATCH | `/api/tasks/{id}` | Bearer | Update only the provided fields |
| DELETE | `/api/tasks/{id}` | Bearer | Delete a task (`204`) |

### Example requests

```bash
# create
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H "Authorization: Bearer dev-token" \
  -H "Content-Type: application/json" \
  -d '{"title": "Ship the API", "priority": "high", "due_date": "2026-12-31"}'

# filter
curl "http://127.0.0.1:8000/api/tasks?status=todo&priority=high&limit=10" \
  -H "Authorization: Bearer dev-token"

# partial update
curl -X PATCH http://127.0.0.1:8000/api/tasks/1 \
  -H "Authorization: Bearer dev-token" \
  -H "Content-Type: application/json" \
  -d '{"status": "doing"}'

# stats
curl http://127.0.0.1:8000/api/tasks/stats -H "Authorization: Bearer dev-token"
```

## Quick start

Requires Python 3.11+ (tested on 3.12).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # optional: set DATABASE_PATH and API_TOKEN
export API_TOKEN=dev-token  # PowerShell: $env:API_TOKEN = "dev-token"
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs, click **Authorize** and use the token from `API_TOKEN` (default `dev-token`).

Configuration is read from environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_PATH` | `tasks.db` | SQLite file; tables/indexes are created on startup |
| `API_TOKEN` | `dev-token` | Bearer token required by `/api/tasks/*` |

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

21 tests cover health, auth (missing/wrong token/scheme), CRUD, validation errors, PUT vs PATCH semantics, pagination, filters, escaped search wildcards, stats and overdue calculation. Each test run uses its own temporary SQLite database.

## Docker

```bash
docker build -t python-api .
docker run --rm -p 8000:8000 -e API_TOKEN=secret -v python_api_data:/data python-api
```

The database lives in the `/data` volume; the container runs as a non-root user.

## Project structure

```
app/
├── main.py            # create_app(), lifespan, router registration
├── config.py          # environment settings
├── database.py        # SQLite connection, transaction helper, schema
├── security.py        # bearer-token dependency (constant-time compare)
├── schemas.py         # Pydantic request/response models
├── crud.py            # all SQL queries
└── routers/
    ├── health.py      # GET /health, GET /
    └── tasks.py       # /api/tasks CRUD + stats
tests/
├── conftest.py        # isolated app fixture (temp SQLite)
├── test_health.py
├── test_auth.py
└── test_tasks.py
Dockerfile
requirements.txt / requirements-dev.txt
.env.example
```
