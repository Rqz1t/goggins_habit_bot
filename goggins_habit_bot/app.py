from __future__ import annotations

import logging
from dataclasses import dataclass, field

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .config import Settings, get_settings
from .handlers import create_router
from .logging_config import setup_logging
from .repository import HabitRepository
from .scheduler import create_scheduler

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class BotRuntime:
    """Owns the bot, dispatcher and scheduler lifecycle."""

    settings: Settings
    repository: HabitRepository
    bot: Bot
    dispatcher: Dispatcher
    scheduler: AsyncIOScheduler
    _stopped: bool = field(default=False, init=False, repr=False)

    async def run(self) -> None:
        """Start infrastructure and run long polling until stopped."""

        await self.repository.initialize()
        self.scheduler.start()
        logger.info("Scheduler started in timezone %s", self.settings.timezone)
        await self.bot.delete_webhook(drop_pending_updates=True)

        try:
            await self.dispatcher.start_polling(self.bot)
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Stop scheduler, dispatcher and Telegram session in an idempotent way."""

        if self._stopped:
            return

        self._stopped = True

        if getattr(self.scheduler, "running", False):
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped.")

        try:
            await self.dispatcher.stop_polling()
        except RuntimeError:
            pass

        if not getattr(self.bot.session, "closed", False):
            await self.bot.session.close()
            logger.info("Telegram session closed.")


def create_runtime(settings: Settings | None = None) -> BotRuntime:
    """Build the bot runtime without starting it."""

    runtime_settings = settings or get_settings()
    if not runtime_settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not configured.")

    repository = HabitRepository(runtime_settings.database_path)
    bot = Bot(token=runtime_settings.bot_token)
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(create_router(repository, runtime_settings))
    scheduler = create_scheduler(bot, repository, runtime_settings)

    return BotRuntime(
        settings=runtime_settings,
        repository=repository,
        bot=bot,
        dispatcher=dispatcher,
        scheduler=scheduler,
    )


async def main() -> None:
    """Convenience coroutine used by the CLI entry point."""

    settings = get_settings()
    setup_logging(settings.log_level)
    runtime = create_runtime(settings)
    await runtime.run()
