from __future__ import annotations

from typing import Literal

from aiogram.filters.callback_data import CallbackData


class DeleteHabitCallback(CallbackData, prefix="delete_habit"):
    habit_id: int


class CheckinCallback(CallbackData, prefix="checkin"):
    action: Literal["done", "failed"]
    habit_id: int
    target_date: str
