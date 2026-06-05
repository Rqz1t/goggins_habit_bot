from __future__ import annotations

import logging
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from .config import Settings
from .keyboards import build_checkin_keyboard
from .messages import (
    MORNING_ALARM_MESSAGE,
    NO_HABITS_EVENING_MESSAGE,
    build_checkin_message,
    build_spam_message,
)
from .repository import HabitRepository

logger = logging.getLogger(__name__)


async def send_morning_alarm(
    bot: Bot,
    repository: HabitRepository,
    _settings: Settings,
) -> None:
    """Send the morning reminder to all registered users."""

    logger.info("Running morning reminder job.")
    users = await repository.list_users()
    if not users:
        logger.info("Morning reminder skipped because no users are registered.")
        return

    for user in users:
        try:
            await bot.send_message(
                chat_id=user.user_id,
                text=MORNING_ALARM_MESSAGE,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to send morning reminder to user %s", user.user_id)


async def send_evening_check(
    bot: Bot,
    repository: HabitRepository,
    settings: Settings,
) -> None:
    """Send the evening check-in message with the current habit list."""

    logger.info("Running evening check-in job.")
    users = await repository.list_users()
    if not users:
        logger.info("Evening check-in skipped because no users are registered.")
        return

    target_date = datetime.now(settings.timezone).date()
    for user in users:
        try:
            habits = await repository.list_habits_with_status(
                user.user_id,
                target_date.isoformat(),
            )
            if not habits:
                await bot.send_message(
                    chat_id=user.user_id,
                    text=NO_HABITS_EVENING_MESSAGE,
                    parse_mode=ParseMode.HTML,
                )
                continue

            await bot.send_message(
                chat_id=user.user_id,
                text=build_checkin_message(habits, target_date),
                reply_markup=build_checkin_keyboard(habits, target_date),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to send evening check-in to user %s", user.user_id)


async def send_evening_spam(
    bot: Bot,
    repository: HabitRepository,
    settings: Settings,
) -> None:
    """Send follow-up reminders for unfinished habits in the late evening window."""

    now = datetime.now(settings.timezone)
    if not (now.hour >= settings.spam_start_hour or now.hour < settings.spam_end_hour):
        return

    logger.info("Running late-evening follow-up job.")
    users = await repository.list_users()
    if not users:
        logger.info("Follow-up job skipped because no users are registered.")
        return

    target_date = now.date()
    if now.hour < settings.spam_end_hour:
        target_date -= timedelta(days=1)

    target_date_str = target_date.isoformat()
    current_time = now.strftime("%H:%M")

    for user in users:
        try:
            unchecked_habits = await repository.list_unchecked_habits(
                user.user_id,
                target_date_str,
            )
            if not unchecked_habits:
                continue

            habits = await repository.list_habits_with_status(
                user.user_id,
                target_date_str,
            )
            await bot.send_message(
                chat_id=user.user_id,
                text=(
                    f"{build_spam_message(current_time, target_date, len(unchecked_habits))}\n\n"
                    f"{build_checkin_message(habits, target_date)}"
                ),
                reply_markup=build_checkin_keyboard(habits, target_date),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to send follow-up reminder to user %s", user.user_id)


def create_scheduler(
    bot: Bot,
    repository: HabitRepository,
    settings: Settings,
) -> AsyncIOScheduler:
    """Configure APScheduler jobs for the bot runtime."""

    scheduler = AsyncIOScheduler(
        timezone=settings.timezone,
        job_defaults={"coalesce": True, "misfire_grace_time": 300},
    )

    scheduler.add_job(
        send_morning_alarm,
        trigger=CronTrigger(hour=settings.morning_hour, minute=0),
        args=[bot, repository, settings],
        id="morning_alarm",
        replace_existing=True,
        name="morning_alarm",
    )
    scheduler.add_job(
        send_evening_check,
        trigger=CronTrigger(hour=settings.evening_hour, minute=0),
        args=[bot, repository, settings],
        id="evening_check",
        replace_existing=True,
        name="evening_check",
    )
    scheduler.add_job(
        send_evening_spam,
        trigger=IntervalTrigger(minutes=settings.spam_interval_minutes),
        args=[bot, repository, settings],
        id="evening_spam",
        replace_existing=True,
        name="evening_spam",
    )

    return scheduler
