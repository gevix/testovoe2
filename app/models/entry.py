import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DiaryEntry(Base):
    """
    ORM model mapping to the `diary_entries` table.

    DDL equivalent:
        CREATE TABLE diary_entries (
            id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
            title       VARCHAR(255) NOT NULL,
            content     TEXT         NOT NULL,
            is_completed BOOLEAN     NOT NULL DEFAULT FALSE,
            created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
            updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
        );
    """

    __tablename__ = "diary_entries"

    # UUID primary key — avoids integer sequence contention under high insert
    # load and makes IDs opaque (no enumeration risk).
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Universally unique identifier for the entry",
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Short headline / subject of the diary entry",
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Full body text of the diary entry",
    )

    # Defaults to False — entries start as pending/unprocessed.
    is_completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="Whether the entry has been marked as completed/processed",
    )

    # server_default=func.now() lets PostgreSQL set the timestamp via NOW(),
    # so the value is consistent with the DB server clock even if the app
    # server clock drifts.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="Timestamp of record creation (set by the database)",
    )

    # onupdate=func.now() tells SQLAlchemy to emit `updated_at = NOW()` in
    # every UPDATE statement that touches this row.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="Timestamp of last modification (refreshed on every UPDATE)",
    )

    def __repr__(self) -> str:
        return (
            f"<DiaryEntry id={self.id} title={self.title!r} "
            f"is_completed={self.is_completed}>"
        )
