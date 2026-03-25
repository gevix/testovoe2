import asyncio
import sys
import os
from logging.config import fileConfig

# Ensure the project root (/app inside Docker, repo root locally) is on the
# Python path so that `from app.xxx import yyy` resolves correctly when
# Alembic is invoked as a CLI command.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# ---------------------------------------------------------------------------
# Import application components so Alembic can see the metadata and config
# ---------------------------------------------------------------------------
from app.core.config import settings
from app.core.database import Base
import app.models  # noqa: F401 — side-effect import registers all ORM models

# ---------------------------------------------------------------------------
# Alembic Config object — provides access to values in alembic.ini
# ---------------------------------------------------------------------------
config = context.config

# Override sqlalchemy.url with the value from our Settings (env var / .env)
# so we never hard-code credentials in alembic.ini.
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Set up Python logging from the alembic.ini [loggers] section
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata for autogenerate support (`alembic revision --autogenerate`)
target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Offline migrations (no live DB connection — generates raw SQL script)
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    Generates a SQL script that can be reviewed and applied manually,
    useful for production environments where you can't run migrations
    directly from the application server.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Render AS UUID instead of CHAR(32) for Postgres UUID columns
        render_as_batch=False,
    )
    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Online migrations (connects to the real database)
# ---------------------------------------------------------------------------

def do_run_migrations(connection: Connection) -> None:
    """Configure the migration context and run pending revisions."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        # compare_type=True makes autogenerate detect column type changes
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Create an async engine and run migrations inside a sync-compatible
    connection context.

    async_engine_from_config reads the sqlalchemy.url we set above.
    NullPool is used here because Alembic migrations are short-lived
    CLI commands that don't benefit from connection pooling.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        # run_sync bridges the async connection to Alembic's synchronous API
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online migration mode."""
    asyncio.run(run_async_migrations())


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
