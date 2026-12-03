"""Application settings loaded from documents/environments/{dev|live}.env."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]
BACKEND_DIR = Path(__file__).resolve().parents[2]


def _load_env_file() -> None:
    env_name = "live" if os.getenv("NODE_ENV") == "production" else "dev"
    env_path = REPO_ROOT / "documents" / "environments" / f"{env_name}.env"
    if env_path.exists():
        load_dotenv(env_path, override=False)


_load_env_file()


class Settings(BaseSettings):
    """Typed configuration matching Admin Vault environment variables."""

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)

    node_env: str = Field(default="development", alias="NODE_ENV")
    port: int = Field(default=3001, alias="PORT")
    frontend_url: str = Field(default="http://localhost:3000", alias="FRONTEND_URL")

    # Database
    db_host: str = Field(default="localhost", alias="DB_HOST")
    db_port: int = Field(default=3306, alias="DB_PORT")
    db_username: str = Field(default="root", alias="DB_USERNAME")
    db_password: str = Field(default="", alias="DB_PASSWORD")
    db_database: str = Field(default="adminvault", alias="DB_DATABASE")
    db_pool_limit: int = Field(default=10, alias="DB_POOL_LIMIT")
    database_url_override: str | None = Field(default=None, alias="DATABASE_URL")

    # JWT
    jwt_secret: str = Field(
        default="2c6ee24b09816a6c6de4f1d3f8c3c0a6559dca86b6f710d930d3603fdbb724",
        alias="JWT_SECRET",
    )
    jwt_refresh_secret_key: str = Field(
        default="bosvault_refresh_secret_secure_key_2026",
        alias="JWT_REFRESH_SECRET_KEY",
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_days: int = 7
    refresh_token_expire_days: int = 7

    # Google OAuth
    google_client_id: str | None = Field(default=None, alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, alias="GOOGLE_CLIENT_SECRET")
    google_callback_url: str = Field(
        default="http://localhost:3001/api/auth-users/google/callback",
        alias="GOOGLE_CALLBACK_URL",
    )

    # Email
    email_user: str | None = Field(default=None, alias="EMAIL_USER")
    email_pass: str | None = Field(default=None, alias="EMAIL_PASS")
    admin_email: str | None = Field(default=None, alias="ADMIN_EMAIL")

    # Uploads & Rate Limits
    upload_dir: str = Field(default="./uploads", alias="UPLOAD_DIR")
    max_file_size: int = Field(default=10485760, alias="MAX_FILE_SIZE")

    @property
    def async_database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        user = quote_plus(self.db_username)
        password = quote_plus(self.db_password)
        return (
            f"mysql+aiomysql://{user}:{password}@{self.db_host}:{self.db_port}/"
            f"{self.db_database}?charset=utf8mb4"
        )

    @property
    def is_production(self) -> bool:
        return self.node_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
