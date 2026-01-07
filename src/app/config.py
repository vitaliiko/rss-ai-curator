from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import os
from zoneinfo import ZoneInfo

DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class Settings:
    database_url: str
    log_level: str
    batch_size: int
    default_timezone: ZoneInfo
    openai_api_key: str | None
    openrouter_api_key: str | None
    openrouter_base_url: str


@dataclass(frozen=True)
class ModelConfig:
    provider: str
    model: str
    temperature: Decimal


def load_settings() -> Settings:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required")

    log_level = os.getenv("LOG_LEVEL", "INFO")
    batch_size = int(os.getenv("BATCH_SIZE", "10"))
    tz_name = os.getenv("DEFAULT_TIMEZONE", "UTC")
    default_timezone = ZoneInfo(tz_name)

    return Settings(
        database_url=database_url,
        log_level=log_level,
        batch_size=batch_size,
        default_timezone=default_timezone,
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
        openrouter_base_url=os.getenv("OPENROUTER_BASE_URL", DEFAULT_OPENROUTER_BASE_URL),
    )
