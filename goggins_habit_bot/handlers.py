from __future__ import annotations

import logging
import random
from html import escape
from datetime import date, datetime

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from .callbacks import CheckinCallback, DeleteHabitCallback
from .config import Settings
from .keyboards import (
    build_checkin_keyboard,
    build_habit_list_keyboard,
    build_main_menu_keyboard,
)
from .messages import (
    ADD_HABIT_PROMPT,
    BUTTON_ADD_HABIT,
    BUTTON_CHECKIN,
    BUTTON_MOTIVATION,
    BUTTON_MY_LIST,
    UNKNOWN_MESSAGE,
    WELCOME_MESSAGE,
    build_checkin_message,
    build_habit_list_message,
)
from .media import pick_random_image
from .phrases import ADD_RESPONSES, DONE_RESPONSES, FAILED_RESPONSES, MOTIVATIONAL_PHRASES
from .repository import HabitRepository
from .states import HabitStates

logger = logging.getLogger(__name__)

MAX_HABIT_NAME_LENGTH = 120


def _normalize_habit_name(raw_value: str) -> str:
    return " ".join(raw_value.split())


def _user_name(message: Message) -> str:
    if message.from_user is None:
        return "unknown"
    return message.from_user.username or message.from_user.full_name or f"user_{message.from_user.id}"


async def _refresh_checkin_message(
    callback: CallbackQuery,
    repository: HabitRepository,
    user_id: int,
    target_date: date,
) -> None:
    checkins = await repository.list_habits_with_status(user_id, target_date.isoformat())
    message_text = build_checkin_message(checkins, target_date)
    keyboard = build_checkin_keyboard(checkins, target_date)

    if callback.message is None:
        return

    try:
        await callback.message.edit_text(
            text=message_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML,
        )
    except TelegramBadRequest as exc:
        logger.warning("Failed to refresh check-in message: %s", exc)


def create_router(repository: HabitRepository, settings: Settings) -> Router:
    """Create the aiogram router with all handlers wired in."""

    router = Router()

    @router.message(CommandStart())
    async def start_command(message: Message) -> None:
        if message.from_user is None:
            logger.warning("Received /start without a user context.")
            return

        try:
            await repository.upsert_user(
                user_id=message.from_user.id,
                username=_user_name(message),
            )
            await message.answer(
                text=WELCOME_MESSAGE,
                reply_markup=build_main_menu_keyboard(),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to handle /start for user %s", message.from_user.id)
            await message.answer(
                text="Произошла ошибка при запуске бота. Попробуй еще раз позже.",
                reply_markup=build_main_menu_keyboard(),
            )

    @router.message(F.text == BUTTON_ADD_HABIT)
    async def start_add_habit(message: Message, state: FSMContext) -> None:
        await state.set_state(HabitStates.waiting_for_name)
        await message.answer(
            text=ADD_HABIT_PROMPT,
            reply_markup=build_main_menu_keyboard(),
            parse_mode=ParseMode.HTML,
        )

    @router.message(Command("cancel"))
    async def cancel_state(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            text="Действие отменено.",
            reply_markup=build_main_menu_keyboard(),
        )

    @router.message(HabitStates.waiting_for_name)
    async def process_habit_name(message: Message, state: FSMContext) -> None:
        if message.from_user is None:
            logger.warning("Habit creation received without user context.")
            return

        raw_text = message.text or ""
        habit_name = _normalize_habit_name(raw_text)
        if not habit_name:
            await message.answer(
                text="Ты прислал пустой текст. Напиши название привычки.",
                reply_markup=build_main_menu_keyboard(),
            )
            return

        if len(habit_name) > MAX_HABIT_NAME_LENGTH:
            await message.answer(
                text=(
                    "Название слишком длинное. Сократи его до "
                    f"{MAX_HABIT_NAME_LENGTH} символов."
                ),
                reply_markup=build_main_menu_keyboard(),
            )
            return

        try:
            await repository.add_habit(message.from_user.id, habit_name)
            await state.clear()
            response = random.choice(ADD_RESPONSES).format(habit=habit_name)
            await message.answer(
                text=f"👊 <b>Записано.</b>\n\n{response}",
                reply_markup=build_main_menu_keyboard(),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception(
                "Failed to add habit for user %s", message.from_user.id
            )
            await message.answer(
                text="Не удалось сохранить привычку. Попробуй еще раз.",
                reply_markup=build_main_menu_keyboard(),
            )

    @router.message(F.text == BUTTON_MY_LIST)
    async def show_habit_list(message: Message) -> None:
        if message.from_user is None:
            logger.warning("Habit list requested without a user context.")
            return

        try:
            habits = await repository.list_habits(message.from_user.id)
            text = build_habit_list_message(habits)
            keyboard = build_habit_list_keyboard(habits) or build_main_menu_keyboard()
            await message.answer(
                text=text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to build habit list for user %s", message.from_user.id)
            await message.answer(
                text="Не удалось загрузить список привычек.",
                reply_markup=build_main_menu_keyboard(),
            )

    @router.callback_query(DeleteHabitCallback.filter())
    async def delete_habit(
        callback: CallbackQuery,
        callback_data: DeleteHabitCallback,
    ) -> None:
        if callback.from_user is None:
            logger.warning("Delete callback without a user context.")
            return

        try:
            habit = await repository.delete_habit(
                habit_id=callback_data.habit_id,
                user_id=callback.from_user.id,
            )
            if habit is None:
                await callback.answer("Эта привычка не найдена.", show_alert=True)
                return

            if callback.message is not None:
                await callback.message.answer(
                    text=(
                        f"🗑️ <b>Привычка «{escape(habit.habit_name)}» удалена.</b>\n\n"
                        "Список очищен. Следующую цель лучше не откладывать."
                    ),
                    parse_mode=ParseMode.HTML,
                )

                habits = await repository.list_habits(callback.from_user.id)
                text = build_habit_list_message(habits)
                keyboard = build_habit_list_keyboard(habits) or build_main_menu_keyboard()
                await callback.message.edit_text(
                    text=text,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML,
                )

            await callback.answer("Привычка удалена.", show_alert=True)
        except TelegramBadRequest as exc:
            logger.warning("Failed to refresh habit list after delete: %s", exc)
            await callback.answer("Привычка удалена.", show_alert=True)
        except Exception:
            logger.exception("Failed to delete habit for user %s", callback.from_user.id)
            await callback.answer("Не удалось удалить привычку.", show_alert=True)

    @router.message(F.text == BUTTON_CHECKIN)
    async def show_checkin(message: Message) -> None:
        if message.from_user is None:
            logger.warning("Check-in requested without a user context.")
            return

        target_date = datetime.now(settings.timezone).date()
        try:
            checkins = await repository.list_habits_with_status(
                message.from_user.id,
                target_date.isoformat(),
            )
            text = build_checkin_message(checkins, target_date)
            keyboard = build_checkin_keyboard(checkins, target_date) or build_main_menu_keyboard()
            await message.answer(
                text=text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to build check-in view for user %s", message.from_user.id)
            await message.answer(
                text="Не удалось открыть отчет по привычкам.",
                reply_markup=build_main_menu_keyboard(),
            )

    @router.callback_query(CheckinCallback.filter())
    async def process_checkin(
        callback: CallbackQuery,
        callback_data: CheckinCallback,
    ) -> None:
        if callback.from_user is None:
            logger.warning("Check-in callback without a user context.")
            return

        if callback_data.action not in {"done", "failed"}:
            await callback.answer("Некорректное действие.", show_alert=True)
            return

        try:
            target_date = date.fromisoformat(callback_data.target_date)
            habit = await repository.get_habit(
                habit_id=callback_data.habit_id,
                user_id=callback.from_user.id,
            )
            if habit is None:
                await callback.answer("Эта привычка не найдена.", show_alert=True)
                return

            await repository.mark_habit_status(
                habit_id=habit.id,
                target_date=callback_data.target_date,
                status=callback_data.action,
            )

            if callback.message is not None:
                response_pool = (
                    DONE_RESPONSES if callback_data.action == "done" else FAILED_RESPONSES
                )
                response = random.choice(response_pool)
                outcome_label = "ОТЧЕТ ПРИНЯТ" if callback_data.action == "done" else "ПРОПУСК"

                await callback.message.answer(
                    text=(
                        f"💪 <b>{outcome_label}: {habit.habit_name}</b>\n\n"
                        f"{response}"
                    ),
                    parse_mode=ParseMode.HTML,
                )

            await _refresh_checkin_message(
                callback=callback,
                repository=repository,
                user_id=callback.from_user.id,
                target_date=target_date,
            )
            await callback.answer("Отмечено.", show_alert=True)
        except ValueError:
            logger.warning(
                "Received invalid date in check-in callback: %s",
                callback_data.target_date,
            )
            await callback.answer("Некорректная дата.", show_alert=True)
        except Exception:
            logger.exception("Failed to process check-in for user %s", callback.from_user.id)
            await callback.answer("Не удалось обновить статус.", show_alert=True)

    @router.message(F.text == BUTTON_MOTIVATION)
    async def send_motivation(message: Message) -> None:
        phrase = random.choice(MOTIVATIONAL_PHRASES)
        asset_path = pick_random_image(settings.motivations_dir)

        try:
            if asset_path is None:
                await message.answer(text=phrase)
                return

            await message.answer_photo(
                photo=FSInputFile(asset_path),
                caption=phrase,
            )
        except Exception:
            logger.exception("Failed to send motivation to user %s", _user_name(message))
            await message.answer(text=phrase)

    @router.message()
    async def unknown_message(message: Message) -> None:
        await message.answer(
            text=UNKNOWN_MESSAGE,
            reply_markup=build_main_menu_keyboard(),
            parse_mode=ParseMode.HTML,
        )

    return router
