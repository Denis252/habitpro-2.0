from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./habitpro.db"
    bot_token: str = ""
    telegram_bot_username: str = ""
    app_secret: str = "development-only-change-me"
    webapp_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"
    redis_url: str = "redis://localhost:6379/0"
    telegram_auth_max_age_seconds: int = 86400
    session_ttl_seconds: int = 3600

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
