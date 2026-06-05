from __future__ import annotations

from datetime import date
from typing import Sequence

from aiogram.types import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from .callbacks import CheckinCallback, DeleteHabitCallback
from .messages import (
    BUTTON_ADD_HABIT,
    BUTTON_CHECKIN,
    BUTTON_MOTIVATION,
    BUTTON_MY_LIST,
)
from .models import Habit, HabitCheckin


def build_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build the persistent reply keyboard used by the bot."""

    builder = ReplyKeyboardBuilder()
    builder.add(
        KeyboardButton(text=BUTTON_ADD_HABIT),
        KeyboardButton(text=BUTTON_MY_LIST),
        KeyboardButton(text=BUTTON_MOTIVATION),
        KeyboardButton(text=BUTTON_CHECKIN),
    )
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def build_habit_list_keyboard(habits: Sequence[Habit]) -> InlineKeyboardMarkup | None:
    """Build the delete keyboard for the habit list."""

    if not habits:
        return None

    builder = InlineKeyboardBuilder()
    for index, habit in enumerate(habits, start=1):
        builder.button(
            text=f"🗑️ Удалить #{index}",
            callback_data=DeleteHabitCallback(habit_id=habit.id).pack(),
        )

    builder.adjust(1)
    return builder.as_markup()


def build_checkin_keyboard(
    habits: Sequence[HabitCheckin],
    target_date: date,
) -> InlineKeyboardMarkup | None:
    """Build the inline keyboard for daily check-ins."""

    if not habits:
        return None

    builder = InlineKeyboardBuilder()
    for habit in habits:
        builder.button(
            text="🟢 Сделал",
            callback_data=CheckinCallback(
                action="done",
                habit_id=habit.id,
                target_date=target_date.isoformat(),
            ).pack(),
        )
        builder.button(
            text="🔴 Пропустил",
            callback_data=CheckinCallback(
                action="failed",
                habit_id=habit.id,
                target_date=target_date.isoformat(),
            ).pack(),
        )

    builder.adjust(2)
    return builder.as_markup()
