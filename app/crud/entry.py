import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entry import DiaryEntry
from app.schemas.entry import DiaryEntryCreate, DiaryEntryUpdate


class CRUDEntry:
    """
    Data-access layer for DiaryEntry.

    All methods are async and operate on an injected AsyncSession.
    The session lifecycle (commit / rollback) is managed by the FastAPI
    dependency in app/core/database.py — CRUD methods only call flush()
    to send SQL to the DB within the current transaction without committing.
    """

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get(
        self, db: AsyncSession, entry_id: uuid.UUID
    ) -> DiaryEntry | None:
        """
        Fetch a single entry by primary key.

        SQL:
            SELECT id, title, content, is_completed, created_at, updated_at
            FROM   diary_entries
            WHERE  id = :entry_id
            LIMIT  1;
        """
        result = await db.execute(
            select(DiaryEntry).where(DiaryEntry.id == entry_id)
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        db: AsyncSession,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[DiaryEntry], int]:
        """
        Return a page of entries (newest first) alongside the total count.

        Two separate queries are issued:

        1. Paginated rows:
            SELECT id, title, content, is_completed, created_at, updated_at
            FROM   diary_entries
            ORDER  BY created_at DESC
            LIMIT  :limit
            OFFSET :offset;

        2. Aggregate count (used for pagination metadata):
            SELECT COUNT(*)
            FROM   diary_entries;

        Note: a single query with a window function (COUNT(*) OVER()) would
        avoid the second round-trip, but two explicit queries are clearer and
        easier for the query planner to optimise independently.
        """
        # -- paginated rows ------------------------------------------------
        rows_stmt = (
            select(DiaryEntry)
            .order_by(DiaryEntry.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows_result = await db.execute(rows_stmt)
        items = list(rows_result.scalars().all())

        # -- total count ---------------------------------------------------
        count_stmt = select(func.count()).select_from(DiaryEntry)
        count_result = await db.execute(count_stmt)
        total: int = count_result.scalar_one()

        return items, total

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create(
        self, db: AsyncSession, *, obj_in: DiaryEntryCreate
    ) -> DiaryEntry:
        """
        Insert a new diary entry.

        SQL (approximate — SQLAlchemy adds RETURNING for asyncpg):
            INSERT INTO diary_entries (id, title, content, is_completed,
                                       created_at, updated_at)
            VALUES (:id, :title, :content, false, NOW(), NOW())
            RETURNING *;

        flush() sends the INSERT to PostgreSQL within the open transaction
        without committing. refresh() re-SELECTs the row so that
        server-generated values (created_at, updated_at) are populated on
        the Python object.
        """
        db_obj = DiaryEntry(
            title=obj_in.title,
            content=obj_in.content,
        )
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def update(
        self,
        db: AsyncSession,
        *,
        db_obj: DiaryEntry,
        obj_in: DiaryEntryUpdate,
    ) -> DiaryEntry:
        """
        Apply a partial or full update to an existing entry.

        model_dump(exclude_unset=True) ensures only fields that were
        explicitly provided in the request body are written — fields omitted
        by the caller are not touched.

        SQL (for a title-only PATCH):
            UPDATE diary_entries
            SET    title      = :new_title,
                   updated_at = :now
            WHERE  id = :id;
        """
        update_data = obj_in.model_dump(exclude_unset=True)

        # Nothing to do — return the unchanged object immediately.
        if not update_data:
            return db_obj

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        # Manually set updated_at because SQLAlchemy's onupdate= clause only
        # fires when the ORM emits an UPDATE via Core — it does not fire when
        # we mutate attributes and then flush.
        db_obj.updated_at = datetime.now(timezone.utc)

        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def complete(
        self, db: AsyncSession, *, db_obj: DiaryEntry
    ) -> DiaryEntry:
        """
        Mark an entry as completed (idempotent — safe to call multiple times).

        SQL:
            UPDATE diary_entries
            SET    is_completed = true,
                   updated_at   = :now
            WHERE  id = :id;
        """
        if db_obj.is_completed:
            # Already completed — skip the write.
            return db_obj

        db_obj.is_completed = True
        db_obj.updated_at = datetime.now(timezone.utc)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, *, db_obj: DiaryEntry) -> None:
        """
        Hard-delete an entry.

        SQL:
            DELETE FROM diary_entries WHERE id = :id;
        """
        await db.delete(db_obj)
        await db.flush()


# Singleton instance — import this throughout the app instead of
# instantiating CRUDEntry directly.
crud_entry = CRUDEntry()
