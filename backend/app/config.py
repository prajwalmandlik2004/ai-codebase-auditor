"""Application configuration loaded from environment variables via Pydantic Settings."""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are read from the process environment and, for local development, from a ``.env``
    file located next to the backend package.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://auditor:auditor_local@localhost:5432/codebase_auditor",
        alias="DATABASE_URL",
    )

    # Neo4j
    neo4j_uri: str = Field(default="bolt://localhost:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="neo4j_local_pass", alias="NEO4J_PASSWORD")

    # OpenAI
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o", alias="OPENAI_MODEL")

    # GitHub OAuth
    github_client_id: str = Field(default="", alias="GITHUB_CLIENT_ID")
    github_client_secret: str = Field(default="", alias="GITHUB_CLIENT_SECRET")

    # JWT
    jwt_secret: str = Field(default="change-me-in-production", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expiry_hours: int = Field(default=24, alias="JWT_EXPIRY_HOURS")

    # Encryption (Fernet key for GitHub access tokens at rest)
    token_encryption_key: str = Field(default="", alias="TOKEN_ENCRYPTION_KEY")

    # App
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    temp_clone_dir: str = Field(default="/tmp/auditor-repos", alias="TEMP_CLONE_DIR")
    max_files_per_audit: int = Field(default=400, alias="MAX_FILES_PER_AUDIT")
    max_file_bytes: int = Field(default=200_000, alias="MAX_FILE_BYTES")

    @field_validator("cors_origins")
    @classmethod
    def _strip_origins(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origin_list(self) -> List[str]:
        """Return CORS origins as a list, splitting on commas."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.startswith("sk-"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
