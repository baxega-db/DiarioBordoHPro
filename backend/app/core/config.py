from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    app_name: str = "Diário de Bordo - Implantação"
    app_env: str = "development"
    app_debug: bool = False
    secret_key: str
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    cors_origins: list[str] | str = ["http://localhost:5173", "http://localhost:8080"]
    initial_admin_name: str = "Administrador"
    initial_admin_email: str = "admin@empresa.local"
    initial_admin_password: str
    uploads_dir: str = "/app/uploads"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("secret_key")
    @classmethod
    def validate_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("SECRET_KEY deve possuir ao menos 32 caracteres")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
