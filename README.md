# Daily Planner / Diary API

A production-ready, fully asynchronous RESTful API for managing personal diary entries. Built as a test assignment demonstrating clean architecture, async database access, and containerised deployment.

---

## Technologies

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Framework | FastAPI (async) |
| ORM | SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 16 |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| Async driver | asyncpg |
| Containerisation | Docker & Docker Compose |

---

## Project Structure

```
.
├── app/
│   ├── main.py                   # FastAPI application factory & lifespan
│   ├── core/
│   │   ├── config.py             # Pydantic-settings — env var / .env loader
│   │   └── database.py           # Async engine, session factory, get_db dependency
│   ├── models/
│   │   └── entry.py              # SQLAlchemy ORM model (DiaryEntry)
│   ├── schemas/
│   │   └── entry.py              # Pydantic v2 request / response schemas
│   ├── crud/
│   │   └── entry.py              # Data-access layer (all DB queries live here)
│   └── api/
│       └── v1/
│           └── endpoints/
│               └── entries.py    # FastAPI router — HTTP handlers only
├── alembic/
│   ├── env.py                    # Async-compatible Alembic environment
│   ├── script.py.mako            # Migration file template
│   └── versions/
│       └── 0001_create_diary_entries_table.py
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh                 # Runs `alembic upgrade head` then starts uvicorn
├── requirements.txt
└── .env.example
```

---

## Running with Docker Compose

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) ≥ 24
- [Docker Compose](https://docs.docker.com/compose/) v2 (included with Docker Desktop)

### Steps

```bash
# 1. Clone / enter the project directory
cd daily-planner-api

# 2. (Optional) copy the example env file — not required for Docker
cp .env.example .env

# 3. Build and start both services (PostgreSQL + FastAPI)
docker compose up --build

# The first run will:
#   • pull the postgres:16-alpine image
#   • build the Python image
#   • wait for Postgres to pass its healthcheck
#   • run `alembic upgrade head` to create the schema
#   • start uvicorn on port 8000

# 4. Open the interactive API docs
open http://localhost:8000/docs
```

To run in the background:

```bash
docker compose up --build -d
docker compose logs -f web   # tail app logs
```

To stop and remove containers:

```bash
docker compose down           # keep the postgres volume
docker compose down -v        # also delete the postgres data volume
```

---

## Running Locally (without Docker)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start a local PostgreSQL instance and create a database, then:
cp .env.example .env
# Edit .env and set DATABASE_URL to point at your local Postgres

# 4. Apply migrations
alembic upgrade head

# 5. Start the development server
uvicorn app.main:app --reload
```

---

## API Documentation

Once the application is running, full interactive documentation is available at:

| UI | URL |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI JSON | http://localhost:8000/openapi.json |

### Endpoint Summary

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness probe |
| `POST` | `/api/v1/entries/` | Create a new diary entry |
| `GET` | `/api/v1/entries/` | List entries (paginated, newest first) |
| `GET` | `/api/v1/entries/{id}` | Get a single entry by UUID |
| `PUT` | `/api/v1/entries/{id}` | Full replacement of an entry |
| `PATCH` | `/api/v1/entries/{id}` | Partial update of an entry |
| `PATCH` | `/api/v1/entries/{id}/complete` | Mark entry as completed |
| `DELETE` | `/api/v1/entries/{id}` | Delete an entry |

### Pagination

The list endpoint supports offset/limit pagination:

```
GET /api/v1/entries/?offset=0&limit=20
```

Response envelope:

```json
{
  "total": 42,
  "limit": 20,
  "offset": 0,
  "items": [ ... ]
}
```

### Quick cURL Examples

```bash
BASE=http://localhost:8000/api/v1

# Create
curl -s -X POST "$BASE/entries/" \
  -H "Content-Type: application/json" \
  -d '{"title": "First entry", "content": "Today was productive."}' | jq

# List (page 1)
curl -s "$BASE/entries/?limit=5&offset=0" | jq

# Get by ID (replace <uuid> with a real id from the create response)
curl -s "$BASE/entries/<uuid>" | jq

# Partial update
curl -s -X PATCH "$BASE/entries/<uuid>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated title"}' | jq

# Mark complete
curl -s -X PATCH "$BASE/entries/<uuid>/complete" | jq

# Delete
curl -s -X DELETE "$BASE/entries/<uuid>" -o /dev/null -w "%{http_code}\n"
```

---

## Database Schema

### Table: `diary_entries`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, `NOT NULL`, default `gen_random_uuid()` | Opaque, collision-resistant identifier |
| `title` | `VARCHAR(255)` | `NOT NULL` | Short headline |
| `content` | `TEXT` | `NOT NULL` | Unlimited body text |
| `is_completed` | `BOOLEAN` | `NOT NULL`, default `false` | Completion / processed flag |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, default `NOW()` | Set once at insert |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL`, default `NOW()` | Refreshed on every update |

### Index

```sql
CREATE INDEX ix_diary_entries_created_at ON diary_entries (created_at DESC);
```

Supports the default `ORDER BY created_at DESC` list query without a full sequential scan.

### Design Decisions

**UUID primary key** — Integer sequences are simpler but leak row count and insertion order to clients. UUID PKs are opaque and safe to expose in URLs.

**TIMESTAMPTZ (timezone-aware)** — Storing timestamps without timezone information is a common source of bugs in multi-region deployments. All timestamps are stored in UTC via `TIMESTAMPTZ` and converted client-side as needed.

**Two-query pagination** — The list endpoint runs one query for the page of rows and a separate `COUNT(*)` for the total. A single query with `COUNT(*) OVER()` (window function) can return both in one round-trip but forces Postgres to compute the count for every row in the result set, making it harder to optimise. The two-query approach lets the planner use the index for the ordered slice and a fast index-only scan for the count.

**Application-managed `updated_at`** — SQLAlchemy's `onupdate=` clause fires when the ORM emits an `UPDATE` statement via Core. When attributes are mutated on an already-loaded object and then flushed, the hook does not reliably fire, so `updated_at` is set explicitly in Python (`datetime.now(timezone.utc)`) before each flush. This makes the behaviour deterministic and independent of ORM internals.

---

## Architecture Notes

```
HTTP Request
    │
    ▼
app/api/v1/endpoints/entries.py   ← routing, HTTP status codes, 404 guards
    │
    ▼
app/crud/entry.py                 ← all SQL logic, ORM queries
    │
    ▼
app/core/database.py              ← async session (AsyncSession)
    │
    ▼
PostgreSQL (asyncpg driver)
```

The layered architecture keeps each file focused on a single responsibility:

- **Endpoints** handle HTTP concerns only (routing, status codes, dependency injection).
- **CRUD** owns all database access — no SQL leaks into route handlers.
- **Schemas** define the contract between the API and its clients, separately from the ORM model.
- **Models** describe the database schema and are never returned directly to clients.
