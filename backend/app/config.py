from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # An absolute path lets scripts and the API share one private .env.
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )
    gemini_api_key: SecretStr = SecretStr("")
    stt_model: str = ""
    llm_model: str = ""
    embedding_model: str = ""
    fast_model: str = ""
    vision_model: str = ""
    tts_model: str = ""
    max_upload_mb: int = Field(default=250, gt=0)
    chunk_seconds: int = Field(default=600, gt=0)
    slide_interval_seconds: int = Field(default=30, gt=0)
    overlap_seconds: int = Field(default=5, ge=0)
    upload_dir: Path = PROJECT_ROOT / "uploads"
    database_path: Path = PROJECT_ROOT / "lecturelens.db"
    frontend_origin: str = ""
    uploads_per_hour: int = Field(default=30, ge=1)

    @model_validator(mode="after")
    def validate_media_settings(self):
        if self.overlap_seconds >= self.chunk_seconds:
            raise ValueError("OVERLAP_SECONDS must be smaller than CHUNK_SECONDS.")
        self.upload_dir = (PROJECT_ROOT / self.upload_dir).resolve()
        return self
