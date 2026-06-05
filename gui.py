from __future__ import annotations

import asyncio
import logging
import queue
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

import bot

LOGGER = logging.getLogger(__name__)


class QueueHandler(logging.Handler):
    """Forward log records into a thread-safe queue."""

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self._log_queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            self._log_queue.put(message)
        except Exception:
            self.handleError(record)


class BotControlApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.log_queue: queue.Queue[str] = queue.Queue()
        self.bot_running = False
        self.bot_thread: threading.Thread | None = None
        self.bot_loop: asyncio.AbstractEventLoop | None = None

        self.colors = {
            "bg": "#0f1115",
            "panel": "#181b22",
            "text": "#e6e9ef",
            "muted": "#8a93a6",
            "accent": "#4ade80",
            "danger": "#ef4444",
            "log": "#b7f7c1",
        }

        self._configure_window()
        self._build_ui()
        self._install_log_bridge()
        self.root.after(100, self._drain_log_queue)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        LOGGER.info("GUI control panel initialized.")

    def _configure_window(self) -> None:
        self.root.title("Goggins Habit Bot Control Panel")
        self.root.geometry("920x640")
        self.root.minsize(800, 560)
        self.root.configure(bg=self.colors["bg"])

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=self.colors["bg"])
        style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["text"])

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=self.colors["panel"], height=90)
        header.pack(fill=tk.X, padx=12, pady=(12, 8))
        header.pack_propagate(False)

        title = tk.Label(
            header,
            text="GOGGINS HABIT BOT",
            font=("Segoe UI", 18, "bold"),
            bg=self.colors["panel"],
            fg=self.colors["accent"],
        )
        title.pack(anchor=tk.W, padx=20, pady=(16, 0))

        subtitle = tk.Label(
            header,
            text="Telegram bot runtime and log console",
            font=("Segoe UI", 10),
            bg=self.colors["panel"],
            fg=self.colors["muted"],
        )
        subtitle.pack(anchor=tk.W, padx=20, pady=(4, 0))

        controls = tk.Frame(self.root, bg=self.colors["panel"], bd=1, relief=tk.FLAT)
        controls.pack(fill=tk.X, padx=12, pady=(0, 8))

        status_frame = tk.Frame(controls, bg=self.colors["panel"])
        status_frame.pack(side=tk.LEFT, padx=20, pady=16)

        tk.Label(
            status_frame,
            text="Bot status:",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors["panel"],
            fg=self.colors["text"],
        ).pack(side=tk.LEFT)

        self.status_value = tk.Label(
            status_frame,
            text="Stopped",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors["panel"],
            fg=self.colors["danger"],
        )
        self.status_value.pack(side=tk.LEFT, padx=(10, 0))

        buttons = tk.Frame(controls, bg=self.colors["panel"])
        buttons.pack(side=tk.RIGHT, padx=20, pady=16)

        self.start_button = tk.Button(
            buttons,
            text="Start bot",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["accent"],
            fg="#0b0f14",
            activebackground=self.colors["text"],
            activeforeground="#0b0f14",
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            command=self.start_bot,
        )
        self.start_button.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_button = tk.Button(
            buttons,
            text="Stop bot",
            font=("Segoe UI", 10, "bold"),
            bg="#323844",
            fg=self.colors["text"],
            activebackground=self.colors["danger"],
            activeforeground=self.colors["text"],
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            state=tk.DISABLED,
            command=self.stop_bot,
        )
        self.stop_button.pack(side=tk.LEFT)

        log_frame = tk.Frame(self.root, bg=self.colors["bg"])
        log_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        tk.Label(
            log_frame,
            text="Runtime log:",
            font=("Segoe UI", 10, "bold"),
            bg=self.colors["bg"],
            fg=self.colors["text"],
        ).pack(anchor=tk.W, pady=(0, 6))

        self.log_display = scrolledtext.ScrolledText(
            log_frame,
            bg="#0a0d12",
            fg=self.colors["log"],
            insertbackground=self.colors["text"],
            font=("Consolas", 10),
            state=tk.DISABLED,
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )
        self.log_display.pack(fill=tk.BOTH, expand=True)

    def _install_log_bridge(self) -> None:
        queue_handler = QueueHandler(self.log_queue)
        queue_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        root_logger = logging.getLogger()
        root_logger.addHandler(queue_handler)
        root_logger.setLevel(getattr(logging, bot.SETTINGS.log_level, logging.INFO))

    def _append_log(self, text: str) -> None:
        self.log_display.configure(state=tk.NORMAL)
        self.log_display.insert(tk.END, text)
        self.log_display.see(tk.END)
        self.log_display.configure(state=tk.DISABLED)

    def _drain_log_queue(self) -> None:
        while True:
            try:
                message = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self._append_log(message + "\n")

        self.root.after(100, self._drain_log_queue)

    def start_bot(self) -> None:
        if self.bot_running:
            return

        if not bot.BOT_TOKEN:
            messagebox.showerror(
                "Configuration error",
                "BOT_TOKEN is not set. Configure it in the .env file first.",
            )
            return

        self.bot_running = True
        self.start_button.configure(state=tk.DISABLED)
        self.stop_button.configure(state=tk.NORMAL)
        self.status_value.configure(text="Running", fg=self.colors["accent"])
        self._append_log("[GUI] Starting bot thread...\n")

        self.bot_loop = asyncio.new_event_loop()
        self.bot_thread = threading.Thread(target=self._run_bot_loop, daemon=True)
        self.bot_thread.start()

    def _run_bot_loop(self) -> None:
        assert self.bot_loop is not None

        asyncio.set_event_loop(self.bot_loop)
        try:
            self.bot_loop.run_until_complete(bot.main())
        except Exception:
            LOGGER.exception("Bot thread crashed.")
        finally:
            self.bot_loop.close()

    def stop_bot(self) -> None:
        if not self.bot_running:
            return

        self.stop_button.configure(state=tk.DISABLED)
        self._append_log("[GUI] Requesting bot shutdown...\n")

        if self.bot_loop is not None and self.bot_loop.is_running():
            asyncio.run_coroutine_threadsafe(bot.stop_bot_gracefully(), self.bot_loop)

        self.root.after(200, self._check_bot_stopped)

    def _check_bot_stopped(self) -> None:
        if self.bot_thread is not None and self.bot_thread.is_alive():
            self.root.after(200, self._check_bot_stopped)
            return

        self.bot_running = False
        self.start_button.configure(state=tk.NORMAL)
        self.status_value.configure(text="Stopped", fg=self.colors["danger"])
        self._append_log("[GUI] Bot stopped.\n")

    def on_closing(self) -> None:
        if self.bot_running:
            should_stop = messagebox.askyesno(
                "Exit",
                "The bot is still running. Stop it and close the application?",
            )
            if not should_stop:
                return

            self.stop_bot()
            self._wait_for_shutdown()
            return

        self.root.destroy()

    def _wait_for_shutdown(self) -> None:
        if self.bot_thread is not None and self.bot_thread.is_alive():
            self.root.after(200, self._wait_for_shutdown)
            return

        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    BotControlApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
