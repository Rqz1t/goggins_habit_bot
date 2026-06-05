from __future__ import annotations

from datetime import date
from html import escape
from typing import Final, Sequence

from .models import Habit, HabitCheckin

BUTTON_ADD_HABIT: Final[str] = "➕ Добавить привычку"
BUTTON_MY_LIST: Final[str] = "📋 Мой список"
BUTTON_MOTIVATION: Final[str] = "🔥 Мотивация"
BUTTON_CHECKIN: Final[str] = "✅ Отметиться за сегодня"

WELCOME_MESSAGE: Final[str] = (
    "🔥 <b>Добро пожаловать в режим дисциплины.</b> 🔥\n\n"
    "Я буду напоминать тебе о привычках, проверять выполнение и не дам "
    "раствориться в самообмане.\n"
    "Добавь первую цель и начни работать по-настоящему."
)

ADD_HABIT_PROMPT: Final[str] = (
    "🏃 <b>Введи свою цель.</b>\n\n"
    "Напиши название привычки, например: <code>Бег 5 км</code> или "
    "<code>Чтение 20 минут</code>.\n"
    "Лучше коротко и конкретно."
)

UNKNOWN_MESSAGE: Final[str] = (
    "🤨 <b>Используй кнопки меню.</b>\n\n"
    "Если ты хочешь добавить привычку, посмотреть список или отметить день, "
    "не нужно писать случайный текст."
)

EMPTY_LIST_MESSAGE: Final[str] = (
    "❌ <b>Пока нет ни одной привычки.</b>\n\n"
    "Добавь первую цель и начни собирать нормальный ритм."
)

EMPTY_CHECKIN_MESSAGE: Final[str] = (
    "❌ <b>У тебя еще нет привычек.</b>\n\n"
    "Сначала добавь хотя бы одну цель, потом уже закрывай день."
)

MORNING_ALARM_MESSAGE: Final[str] = (
    "🌅 <b>Подъем.</b>\n\n"
    "Не жди настроения. Вставай и делай свою работу."
)

NO_HABITS_EVENING_MESSAGE: Final[str] = (
    "🌇 <b>Вечерняя проверка.</b>\n\n"
    "У тебя пока нет привычек. Добавь первую цель, чтобы день вообще "
    "было за что оценивать."
)


def build_habit_list_message(habits: Sequence[Habit]) -> str:
    """Format the user's habit list as HTML."""

    if not habits:
        return EMPTY_LIST_MESSAGE

    lines = ["📋 <b>ТВОИ ПРИВЫЧКИ</b>", "", "Список того, что ты обязался делать:", ""]
    for index, habit in enumerate(habits, start=1):
        lines.append(f"{index}. <b>{escape(habit.habit_name)}</b>")

    return "\n".join(lines)


def build_checkin_message(habits: Sequence[HabitCheckin], target_date: date) -> str:
    """Format the daily check-in message as HTML."""

    if not habits:
        return EMPTY_CHECKIN_MESSAGE

    status_labels = {
        None: "⏳ не отмечено",
        "done": "🔥 выполнено",
        "failed": "🚫 пропущено",
    }

    lines = [
        f"📋 <b>Отчет за {escape(target_date.isoformat())}</b>",
        "",
        "Закрывай привычки по одной и не оставляй хвостов.",
        "",
    ]
    for index, habit in enumerate(habits, start=1):
        status_label = status_labels.get(habit.status, "⏳ не отмечено")
        lines.append(
            f"{index}. <b>{escape(habit.habit_name)}</b> — {status_label}"
        )

    return "\n".join(lines)


def build_spam_message(
    current_time: str,
    target_date: date,
    remaining_count: int,
) -> str:
    """Format the late-evening reminder message."""

    return (
        "🚨 <b>Напоминание по привычкам.</b> 🚨\n\n"
        f"Сейчас <b>{escape(current_time)}</b>, а за "
        f"<b>{escape(target_date.isoformat())}</b> у тебя осталось "
        f"<b>{remaining_count}</b> незакрытых задач.\n"
        "Закрой их сейчас и не откладывай на потом."
    )
