from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class HabitStates(StatesGroup):
    """FSM states used when creating a habit."""

    waiting_for_name = State()
