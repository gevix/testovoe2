# Import all models here so that Alembic's autogenerate can discover them
from app.models.entry import DiaryEntry  # noqa: F401

__all__ = ["DiaryEntry"]
