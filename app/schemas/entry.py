import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class DiaryEntryCreate(BaseModel):
    """Payload for POST /entries — all fields required."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        examples=["Morning reflection"],
        description="Short headline for the diary entry",
    )
    content: str = Field(
        ...,
        min_length=1,
        examples=["Today I learned about SQLAlchemy async sessions…"],
        description="Full body text of the diary entry",
    )


class DiaryEntryUpdate(BaseModel):
    """
    Payload for PATCH /entries/{id} — all fields optional (partial update).
    Only fields that are explicitly provided will be written to the database.
    """

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="New title (omit to leave unchanged)",
    )
    content: str | None = Field(
        default=None,
        min_length=1,
        description="New content (omit to leave unchanged)",
    )
    is_completed: bool | None = Field(
        default=None,
        description="Completion flag (omit to leave unchanged)",
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class DiaryEntryResponse(BaseModel):
    """
    Full representation of a DiaryEntry returned to the client.
    `from_attributes=True` enables ORM-mode so Pydantic can read SQLAlchemy
    model instances directly (it reads attributes instead of dict keys).
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content: str
    is_completed: bool
    created_at: datetime
    updated_at: datetime


class PaginatedResponse(BaseModel):
    """Envelope for paginated list responses."""

    total: int = Field(..., description="Total number of entries in the database")
    limit: int = Field(..., description="Page size used for this request")
    offset: int = Field(..., description="Number of records skipped")
    items: list[DiaryEntryResponse] = Field(..., description="Entries for this page")
