# Goggins Habit Bot

Production-ready Telegram habit tracker built with `aiogram 3`, SQLite and
APScheduler. The bot helps users create daily habits, mark them as completed or
missed, and receive scheduled reminders.

The project is structured as a small maintainable Python application instead of
a single script: configuration, handlers, storage, keyboards, scheduler jobs and
runtime lifecycle are split into separate modules.

## Features

- Habit creation, listing and deletion.
- Daily check-ins with inline Telegram buttons.
- SQLite storage with foreign keys, indexes and WAL mode.
- Scheduled morning reminders and evening check-ins.
- Late-evening follow-up reminders for unfinished habits.
- Optional motivation images from a local directory.
- Tkinter control panel for starting, stopping and monitoring the bot.
- Environment-based configuration with `.env` support.
- Structured logging via the standard `logging` module.

## Tech Stack

- Python 3.10+
- aiogram 3
- APScheduler
- SQLite
- python-dotenv
- Tkinter

## Project Structure

```text
.
+-- bot.py
+-- gui.py
+-- requirements.txt
+-- README.md
+-- .env.example
+-- goggins_habit_bot/
|   +-- app.py
|   +-- callbacks.py
|   +-- config.py
|   +-- handlers.py
|   +-- keyboards.py
|   +-- logging_config.py
|   +-- media.py
|   +-- messages.py
|   +-- models.py
|   +-- phrases.py
|   +-- repository.py
|   +-- scheduler.py
|   +-- states.py
|   +-- __init__.py
+-- motivations/
```

## Installation

Clone the repository and create a virtual environment:

```powershell
git clone https://github.com/<your-username>/goggins_habit_bot.git
cd goggins_habit_bot
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a local environment file:

```powershell
copy .env.example .env
```

Set `BOT_TOKEN` in `.env`. You can get a Telegram bot token from
[@BotFather](https://t.me/BotFather).

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `BOT_TOKEN` | required | Telegram bot token. |
| `DB_PATH` | `goggins_bot.db` | SQLite database path. |
| `TIMEZONE` | `Europe/Warsaw` | IANA timezone used by scheduled jobs. |
| `LOG_LEVEL` | `INFO` | Logging level. |
| `MORNING_HOUR` | `7` | Morning reminder hour. |
| `EVENING_HOUR` | `21` | Evening check-in hour. |
| `SPAM_START_HOUR` | `21` | Start hour for follow-up reminders. |
| `SPAM_END_HOUR` | `3` | End hour for follow-up reminders. |
| `SPAM_INTERVAL_MINUTES` | `30` | Follow-up reminder interval. |
| `MOTIVATIONS_DIR` | `motivations` | Directory with optional image assets. |

Never commit `.env` or real bot tokens. The repository includes `.env.example`
only as a template.

## Running The Bot

Start the bot from the command line:

```powershell
python bot.py
```

Run the optional desktop control panel:

```powershell
python gui.py
```

## Development Checks

Compile all Python files:

```powershell
Get-ChildItem -Path . -Filter *.py -Recurse | ForEach-Object {
    python -m py_compile $_.FullName
}
```

Run a quick import check:

```powershell
python -c "import bot; import gui; print('ok')"
```

## Architecture Notes

- `app.py` owns the bot runtime lifecycle: bot, dispatcher, scheduler and
  graceful shutdown.
- `handlers.py` contains Telegram handlers and user-facing workflow logic.
- `repository.py` wraps SQLite calls in `asyncio.to_thread`, so database work
  does not block the event loop.
- `scheduler.py` defines APScheduler jobs for reminders.
- `config.py` loads settings from environment variables and `.env`.
- `messages.py`, `phrases.py` and `keyboards.py` keep UI text and Telegram
  markup separate from business logic.

## GitHub Publishing

If this folder is not a Git repository yet:

```powershell
git init
git add .
git commit -m "Initial production-ready bot refactor"
git branch -M main
git remote add origin https://github.com/<your-username>/goggins_habit_bot.git
git push -u origin main
```

If the remote repository already exists and this folder is already initialized:

```powershell
git status
git add .
git commit -m "Refactor Telegram habit bot"
git push
```

Before pushing, verify that `.env`, `build/`, `dist/`, `__pycache__/` and local
database files are not staged.
