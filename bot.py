from __future__ import annotations

import asyncio
import logging
from typing import Final

from goggins_habit_bot.app import BotRuntime, create_runtime
from goggins_habit_bot.config import get_settings
from goggins_habit_bot.logging_config import setup_logging

SETTINGS = get_settings()
BOT_TOKEN: Final[str] = SETTINGS.bot_token
DB_PATH: Final[str] = str(SETTINGS.database_path)
TIMEZONE: Final[str] = SETTINGS.timezone.key

_runtime: BotRuntime | None = None
_logger = logging.getLogger(__name__)


async def main() -> None:
    """Start the Telegram bot runtime."""

    global _runtime

    setup_logging(SETTINGS.log_level)
    if not SETTINGS.bot_token:
        raise RuntimeError("BOT_TOKEN must be configured in the environment.")

    _runtime = create_runtime(SETTINGS)
    try:
        await _runtime.run()
    finally:
        await _runtime.stop()
        _runtime = None


async def stop_bot_gracefully() -> None:
    """Stop the currently running bot runtime if it exists."""

    if _runtime is None:
        return

    await _runtime.stop()


if __name__ == "__main__":
    setup_logging(SETTINGS.log_level)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        _logger.info("Bot stopped by user.")
