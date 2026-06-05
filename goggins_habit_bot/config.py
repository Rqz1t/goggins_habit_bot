from __future__ import annotations

import logging
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Settings:
    """Application settings loaded from environment variables."""

    bot_token: str
    database_path: Path
    timezone: ZoneInfo
    log_level: str = "INFO"
    morning_hour: int = 7
    evening_hour: int = 21
    spam_start_hour: int = 21
    spam_end_hour: int = 3
    spam_interval_minutes: int = 30
    motivations_dir: Path = Path("motivations")


def _candidate_env_paths() -> list[Path]:
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]

    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates = [exe_dir / ".env", exe_dir.parent / ".env", *candidates]

    unique_candidates: list[Path] = []
    for candidate in candidates:
        if candidate not in unique_candidates:
            unique_candidates.append(candidate)

    return unique_candidates


def _load_environment() -> None:
    for env_path in _candidate_env_paths():
        if env_path.is_file():
            load_dotenv(env_path)
            logger.info("Loaded configuration from %s", env_path)
            return

    load_dotenv()
    logger.warning(
        "No .env file found in the expected locations. Using environment "
        "variables only."
    )


def _read_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default

    try:
        return int(raw_value)
    except ValueError:
        logger.warning("Invalid integer for %s=%r. Using %s.", name, raw_value, default)
        return default


def _read_timezone(name: str, default: str) -> ZoneInfo:
    timezone_name = os.getenv(name, default).strip() or default
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise RuntimeError(f"Unsupported timezone: {timezone_name}") from exc


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""

    _load_environment()

    return Settings(
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
        database_path=Path(os.getenv("DB_PATH", "goggins_bot.db")).expanduser(),
        timezone=_read_timezone("TIMEZONE", "Europe/Warsaw"),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        morning_hour=_read_int("MORNING_HOUR", 7),
        evening_hour=_read_int("EVENING_HOUR", 21),
        spam_start_hour=_read_int("SPAM_START_HOUR", 21),
        spam_end_hour=_read_int("SPAM_END_HOUR", 3),
        spam_interval_minutes=max(1, _read_int("SPAM_INTERVAL_MINUTES", 30)),
        motivations_dir=Path(os.getenv("MOTIVATIONS_DIR", "motivations")).expanduser(),
    )
