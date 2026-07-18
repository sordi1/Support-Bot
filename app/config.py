from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-4-8"
    telegram_bot_token: str | None = None
    redis_url: str | None = None
    handoff_webhook_url: str | None = None
    database_path: str = "./data/orders.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
