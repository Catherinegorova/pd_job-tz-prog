from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(ValueError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    bot_token: str
    records_url: str
    db_path: str = "data/history.db"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    source_timeout: float = 5.0
    log_level: str = "INFO"


def load_settings() -> Settings:
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    records_url = os.getenv("RECORDS_URL", "").strip()

    if not records_url:
        raise ConfigError("RECORDS_URL is required")
    if not bot_token:
        raise ConfigError("BOT_TOKEN is required")

    try:
        api_port = int(os.getenv("API_PORT", "8000"))
    except ValueError as exc:
        raise ConfigError("API_PORT must be an integer") from exc

    try:
        source_timeout = float(os.getenv("SOURCE_TIMEOUT", "5.0"))
    except ValueError as exc:
        raise ConfigError("SOURCE_TIMEOUT must be a number") from exc

    if source_timeout <= 0:
        raise ConfigError("SOURCE_TIMEOUT must be positive")

    return Settings(
        bot_token=bot_token,
        records_url=records_url,
        db_path=os.getenv("DB_PATH", "data/history.db").strip() or "data/history.db",
        api_host=os.getenv("API_HOST", "0.0.0.0").strip() or "0.0.0.0",
        api_port=api_port,
        source_timeout=source_timeout,
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )
