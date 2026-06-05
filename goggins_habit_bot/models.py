from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

CheckinStatus = Literal["done", "failed"]


@dataclass(frozen=True, slots=True)
class User:
    user_id: int
    username: str


@dataclass(frozen=True, slots=True)
class Habit:
    id: int
    user_id: int
    habit_name: str


@dataclass(frozen=True, slots=True)
class HabitCheckin:
    id: int
    habit_name: str
    status: CheckinStatus | None
