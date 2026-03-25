from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or a .env file.
    Pydantic-settings handles type coercion and validation automatically.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://planner:planner_secret@localhost:5432/planner_db"
    )

    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Daily Planner API"


settings = Settings()
