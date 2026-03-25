import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.crud.entry import crud_entry
from app.schemas.entry import (
    DiaryEntryCreate,
    DiaryEntryResponse,
    DiaryEntryUpdate,
    PaginatedResponse,
)

router = APIRouter(prefix="/entries", tags=["Diary Entries"])

# Type alias for the injected database session dependency.
DBSession = Annotated[AsyncSession, Depends(get_db)]


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=DiaryEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a diary entry",
)
async def create_entry(payload: DiaryEntryCreate, db: DBSession):
    """
    Create a new diary entry with the provided **title** and **content**.

    Returns the created entry with server-generated `id`, `created_at`,
    and `updated_at` fields populated.
    """
    return await crud_entry.create(db, obj_in=payload)


# ---------------------------------------------------------------------------
# Read — list
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=PaginatedResponse,
    summary="List diary entries (paginated)",
)
async def list_entries(
    db: DBSession,
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(
        default=20, ge=1, le=100, description="Maximum records to return (1–100)"
    ),
):
    """
    Return a paginated list of diary entries ordered by `created_at` descending
    (newest first).

    Use `offset` and `limit` for cursor-free pagination:
    - Page 1: `?offset=0&limit=20`
    - Page 2: `?offset=20&limit=20`
    """
    items, total = await crud_entry.get_multi(db, offset=offset, limit=limit)
    return PaginatedResponse(total=total, limit=limit, offset=offset, items=items)


# ---------------------------------------------------------------------------
# Read — single
# ---------------------------------------------------------------------------

@router.get(
    "/{entry_id}",
    response_model=DiaryEntryResponse,
    summary="Get a diary entry by ID",
)
async def get_entry(entry_id: uuid.UUID, db: DBSession):
    """Retrieve a single diary entry by its UUID primary key."""
    entry = await crud_entry.get(db, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} not found.",
        )
    return entry


# ---------------------------------------------------------------------------
# Update — full replacement (PUT)
# ---------------------------------------------------------------------------

@router.put(
    "/{entry_id}",
    response_model=DiaryEntryResponse,
    summary="Fully replace a diary entry",
)
async def replace_entry(
    entry_id: uuid.UUID, payload: DiaryEntryCreate, db: DBSession
):
    """
    Full update — **all** writable fields (`title`, `content`) must be
    supplied.  This mirrors HTTP PUT semantics: the resource is replaced
    with the provided representation.
    """
    entry = await crud_entry.get(db, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} not found.",
        )
    return await crud_entry.update(
        db,
        db_obj=entry,
        obj_in=DiaryEntryUpdate(**payload.model_dump()),
    )


# ---------------------------------------------------------------------------
# Update — partial (PATCH)
# ---------------------------------------------------------------------------

@router.patch(
    "/{entry_id}",
    response_model=DiaryEntryResponse,
    summary="Partially update a diary entry",
)
async def partial_update_entry(
    entry_id: uuid.UUID, payload: DiaryEntryUpdate, db: DBSession
):
    """
    Partial update — only the fields present in the request body are
    modified.  Omitted fields retain their current values.

    Example: send `{"is_completed": true}` to toggle completion without
    touching `title` or `content`.
    """
    entry = await crud_entry.get(db, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} not found.",
        )
    return await crud_entry.update(db, db_obj=entry, obj_in=payload)


# ---------------------------------------------------------------------------
# Complete (dedicated action endpoint)
# ---------------------------------------------------------------------------

@router.patch(
    "/{entry_id}/complete",
    response_model=DiaryEntryResponse,
    summary="Mark a diary entry as completed",
)
async def complete_entry(entry_id: uuid.UUID, db: DBSession):
    """
    Mark the entry identified by `entry_id` as **completed / processed**.

    This is an idempotent operation — calling it on an already-completed
    entry is safe and returns the unchanged entry with HTTP 200.
    """
    entry = await crud_entry.get(db, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} not found.",
        )
    return await crud_entry.complete(db, db_obj=entry)


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a diary entry",
)
async def delete_entry(entry_id: uuid.UUID, db: DBSession):
    """
    Permanently delete the diary entry with the given `entry_id`.

    Returns **204 No Content** on success.
    """
    entry = await crud_entry.get(db, entry_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} not found.",
        )
    await crud_entry.delete(db, db_obj=entry)
