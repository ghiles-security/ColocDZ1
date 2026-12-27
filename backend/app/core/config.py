"""Configuration lue exclusivement depuis les variables d'environnement."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    jwt_secret: str = Field(min_length=32)
    jwt_expire_hours: int = Field(default=24, gt=0)
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frankfurter_api_url: str = "https://api.frankfurter.dev/v2"

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Neon et Supabase donnent postgres:// ou postgresql:// : on force psycopg 3."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL doit désigner une base PostgreSQL")
        return value

    @property
    def cors_origins(self) -> list[str]:
        origins = (item.strip().rstrip("/") for item in self.allowed_origins.split(","))
        return [origin for origin in origins if origin and origin != "*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
