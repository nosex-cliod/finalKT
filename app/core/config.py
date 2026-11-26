from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Helpdesk API"
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/helpdesk"
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = "dev-secret-key-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    bcrypt_rounds: int = 12

    # Явный список origin через запятую. "*" запрещён.
    cors_origins: str = "http://localhost:8081"

    rate_limit_login: str = "5/minute"
    rate_limit_storage_uri: str | None = None  # по умолчанию используется redis_url

    celery_task_always_eager: bool = False

    # Необязательный администратор, создаётся при старте контейнера
    admin_email: str | None = None
    admin_password: str | None = None
    admin_full_name: str = "Administrator"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        # Railway/Heroku отдают postgres:// или postgresql:// без драйвера
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg2://" + v[len("postgresql://"):]
        return v

    @field_validator("cors_origins")
    @classmethod
    def forbid_wildcard(cls, v: str) -> str:
        if "*" in v:
            raise ValueError("CORS_ORIGINS должен содержать явные origin, а не '*'")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
