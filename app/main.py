from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import entries
from app.core.config import settings
from app.core.database import engine


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Async context manager executed once at startup and once at shutdown.

    Startup:
        - Database migrations are handled externally by Alembic (see
          entrypoint.sh).  No DDL is emitted here.

    Shutdown:
        - engine.dispose() closes all pooled connections gracefully so that
          PostgreSQL does not log "connection closed unexpectedly" warnings.
    """
    yield
    await engine.dispose()


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "A clean, fully-async RESTful API for managing daily diary entries. "
        "Built with FastAPI, SQLAlchemy 2.0 (async), and PostgreSQL."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict in production to known origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(entries.router, prefix=settings.API_V1_STR)


# ---------------------------------------------------------------------------
# Utility endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"], summary="Liveness probe")
async def health_check():
    """Returns 200 OK when the application is running."""
    return {"status": "ok"}
