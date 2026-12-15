"""Application configuration loaded from environment."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_name: str = "Nutanix Infrastructure Management Platform"
    api_v1_prefix: str = "/api/v1"
    environment: str = Field(default="development", pattern="^(development|test|production)$")

    # Database
    database_url: str = "postgresql+psycopg://platform:platform@localhost:5432/platform"
    db_pool_size: int = 5
    db_pool_max_overflow: int = 10
    db_echo: bool = False

    # Phase 1 integration
    ahv_api_url: str = "http://localhost:8000"
    ahv_timeout_seconds: float = 10.0

    # Auth (Phase 7)
    auth_enabled: bool = False  # toggled on in session 7.4
    jwt_secret: str = "change-me-in-prod"
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7
    jwt_issuer: str = "nutanix-platform"


settings = Settings()
