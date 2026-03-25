from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# create_async_engine wraps asyncpg under the hood.
# pool_pre_ping=True issues a lightweight "SELECT 1" before each checkout to
# discard stale connections that were closed on the DB side.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,          # Set to True to log every SQL statement (dev only)
    pool_pre_ping=True,
    pool_size=10,        # Number of persistent connections in the pool
    max_overflow=20,     # Extra connections allowed when pool is exhausted
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
# async_sessionmaker is the v2 replacement for sessionmaker(class_=AsyncSession).
# expire_on_commit=False keeps ORM objects usable after commit (important for
# async flows where lazy-loading is not available).
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ---------------------------------------------------------------------------
# Declarative base
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    """Single metadata registry for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a transactional AsyncSession.

    - Yields the session to the route handler.
    - Commits on success, rolls back on any exception.
    - The `async with` on AsyncSessionLocal ensures the underlying connection
      is returned to the pool when the context exits.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
