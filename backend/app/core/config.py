"""Application configuration for CYBER-INTEL.

This module centralizes environment-based settings. Real secrets must be supplied
through a local `.env` file or the deployment environment; they are intentionally
not hard-coded in source code.
"""

from functools import lru_cache
from typing import Optional

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    project_name: str = Field(default="CYBER-INTEL", alias="PROJECT_NAME")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")

    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")

    database_url: Optional[str] = Field(default=None, alias="DATABASE_URL")

    jwt_secret_key: Optional[SecretStr] = Field(default=None, alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")

    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    max_upload_size_mb: int = Field(default=10, alias="MAX_UPLOAD_SIZE_MB")
    upload_dir: str = Field(default="storage/evidence", alias="UPLOAD_DIR")

    similarity_threshold: float = Field(default=0.45, ge=0, le=1, alias="SIMILARITY_THRESHOLD")
    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL_NAME",
    )
    enable_sentence_transformer: bool = Field(default=True, alias="ENABLE_SENTENCE_TRANSFORMER")
    classification_confidence_threshold: float = Field(
        default=0.25,
        ge=0,
        le=1,
        alias="CLASSIFICATION_CONFIDENCE_THRESHOLD",
    )

    enable_ocr: bool = Field(default=False, alias="ENABLE_OCR")
    tesseract_cmd: Optional[str] = Field(default=None, alias="TESSERACT_CMD")

    @property
    def cors_origin_list(self) -> list[str]:
        """Return CORS origins from a comma-separated environment value."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_development(self) -> bool:
        """Whether the app is running in a local/development mode."""
        return self.environment.lower() in {"dev", "development", "local"}


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
