"""Application settings, read from environment variables (or a .env file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Core ---
    app_name: str = "NormaMonitor"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://norma:norma@localhost:5432/norma"
    public_site_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"

    # --- Auth ---
    jwt_secret: str = "change-me-in-production"
    jwt_expire_minutes: int = 60 * 24 * 7

    # --- AI (Claude) ---
    anthropic_api_key: str = ""
    # Fast, cheap model: classification, query planning, Q&A answers.
    ai_model_fast: str = "claude-haiku-5-5"
    # Stronger model: detailed and short summaries, deep answers.
    ai_model_smart: str = "claude-sonnet-5-5"
    # Longest document text (characters) sent to the model in one request.
    # The unread remainder is reported in the summary's "limits" section.
    ai_max_doc_chars: int = 150_000
    # One automatic repair round when a draft fails the template rules.
    ai_repair_attempts: int = 1

    # --- Plans: how many sectors a user can follow, questions per day ---
    plan_free_sectors: int = 1
    plan_pro_sectors: int = 3
    plan_corporate_sectors: int = 12
    plan_free_questions_per_day: int = 5
    plan_pro_questions_per_day: int = 100
    plan_corporate_questions_per_day: int = 500

    # --- Telegram (bot + Mini App) ---
    telegram_bot_token: str = ""
    telegram_bot_username: str = ""  # without @, for t.me links
    # HTTPS address of the Mini App, e.g. https://normamonitor.uz/tg
    telegram_webapp_url: str = ""
    # Channel for approved summaries: @channel_name or -100...; empty = off
    telegram_channel_id: str = ""
    # How old Mini App login data may be (seconds)
    telegram_auth_max_age: int = 24 * 3600

    # --- Collectors ---
    # Comma-separated listing pages to discover new documents from.
    lex_discovery_urls: str = ""
    regulation_discovery_urls: str = ""
    collector_user_agent: str = "NormaMonitorBot/0.1 (+contact: admin@normamonitor.uz)"
    collector_delay_seconds: float = 2.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
