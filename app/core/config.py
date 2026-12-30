from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    APP_NAME: str = "AI Document Intelligence Platform"

    APP_VERSION: str = "1.0.0"

    DEBUG: bool = True

    INPUT_DIR: Path = PROJECT_ROOT / "data" / "input"

    PROCESSED_DIR: Path = PROJECT_ROOT / "data" / "processed"

    OUTPUT_DIR: Path = PROJECT_ROOT / "data" / "output"

    LOG_DIR: Path = PROJECT_ROOT / "logs"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
