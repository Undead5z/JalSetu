from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "JalSetu API"
    environment: str = "development"
    database_url: str = "sqlite:///./jalsetu.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    jrc_comparison_concurrency: int = Field(default=2, gt=0)

    model_config = SettingsConfigDict(env_file=".env", env_prefix="JALSETU_", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
