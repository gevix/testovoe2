"""create diary_entries table

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Creates the `diary_entries` table.

    Equivalent DDL:

        CREATE TABLE diary_entries (
            id           UUID         NOT NULL DEFAULT gen_random_uuid(),
            title        VARCHAR(255) NOT NULL,
            content      TEXT         NOT NULL,
            is_completed BOOLEAN      NOT NULL DEFAULT FALSE,
            created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
            updated_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
            PRIMARY KEY (id)
        );

        CREATE INDEX ix_diary_entries_created_at
            ON diary_entries (created_at DESC);

    Design decisions:
    - UUID PK: avoids sequential integer leakage and plays well with
      distributed or sharded inserts.
    - TIMESTAMPTZ (timezone-aware): stores UTC offsets so clients in
      different timezones always receive unambiguous timestamps.
    - created_at index: the default list endpoint sorts by created_at DESC,
      so a BTREE index on that column avoids a full sequential scan.
    """
    op.create_table(
        "diary_entries",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "is_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    # Supporting index for the default ORDER BY created_at DESC query
    op.create_index(
        "ix_diary_entries_created_at",
        "diary_entries",
        [sa.text("created_at DESC")],
    )


def downgrade() -> None:
    """
    Drops the `diary_entries` table and all dependent objects.

        DROP INDEX  ix_diary_entries_created_at;
        DROP TABLE  diary_entries;
    """
    op.drop_index("ix_diary_entries_created_at", table_name="diary_entries")
    op.drop_table("diary_entries")
