from __future__ import annotations

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from transcribe.engine.transcriber import (
    DEFAULT_MODEL,
    MODEL_SIZES,
    SUPPORTED_EXTENSIONS,
    TranscriptionResult,
    Transcriber,
)
from transcribe.export.exporter import save_as

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCEPT_FILETYPES = [
    ("Audio files", " ".join(f"*{e}" for e in sorted(SUPPORTED_EXTENSIONS))),
    ("OGG", "*.ogg"),
    ("M4A", "*.m4a"),
    ("MP3", "*.mp3"),
    ("WAV", "*.wav"),
    ("FLAC", "*.flac"),
    ("All files", "*.*"),
]


class TranscribeApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("TransCribe")
        self.geometry("820x640")
        self.resizable(True, True)
        self.minsize(640, 500)

        self._transcriber = Transcriber()
        self._result: TranscriptionResult | None = None
        self._audio_path: Path | None = None

        self._build_ui()

    # ------------------------------------------------------------------ build

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # ── top: file picker
        top = ctk.CTkFrame(self)
        top.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 4))
        top.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(top, text="Файл:").grid(row=0, column=0, padx=(12, 6), pady=10)

        self._file_var = ctk.StringVar(value="Файл не выбран")
        ctk.CTkLabel(top, textvariable=self._file_var, anchor="w").grid(
            row=0, column=1, sticky="ew", padx=6, pady=10
        )

        ctk.CTkButton(top, text="Выбрать…", width=110, command=self._pick_file).grid(
            row=0, column=2, padx=(6, 12), pady=10
        )

        # ── model selector
        ctrl = ctk.CTkFrame(self)
        ctrl.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        ctrl.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(ctrl, text="Модель:").grid(row=0, column=0, padx=(12, 6), pady=10)
        self._model_var = ctk.StringVar(value=DEFAULT_MODEL)
        ctk.CTkOptionMenu(ctrl, values=list(MODEL_SIZES.keys()), variable=self._model_var).grid(
            row=0, column=1, sticky="w", padx=6, pady=10
        )

        self._start_btn = ctk.CTkButton(
            ctrl, text="Транскрибировать", width=160, command=self._start
        )
        self._start_btn.grid(row=0, column=2, padx=(6, 12), pady=10)

        # ── progress bar + status label
        prog_frame = ctk.CTkFrame(self)
        prog_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=4)
        prog_frame.grid_columnconfigure(0, weight=1)

        self._progress = ctk.CTkProgressBar(prog_frame)
        self._progress.set(0)
        self._progress.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))

        self._status_var = ctk.StringVar(value="")
        ctk.CTkLabel(prog_frame, textvariable=self._status_var, anchor="w").grid(
            row=1, column=0, sticky="ew", padx=12, pady=(0, 8)
        )

        # ── text area
        text_frame = ctk.CTkFrame(self)
        text_frame.grid(row=3, column=0, sticky="nsew", padx=16, pady=4)
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)

        self._textbox = ctk.CTkTextbox(text_frame, wrap="word", font=("", 14))
        self._textbox.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # ── bottom: language label + save button
        bot = ctk.CTkFrame(self)
        bot.grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 16))
        bot.grid_columnconfigure(1, weight=1)

        self._lang_var = ctk.StringVar(value="")
        ctk.CTkLabel(bot, textvariable=self._lang_var, anchor="w").grid(
            row=0, column=0, padx=12, pady=10
        )

        self._save_btn = ctk.CTkButton(
            bot, text="Сохранить…", width=120, state="disabled", command=self._save
        )
        self._save_btn.grid(row=0, column=2, padx=(6, 12), pady=10)

    # ---------------------------------------------------------------- actions

    def _pick_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=ACCEPT_FILETYPES)
        if not path:
            return
        self._audio_path = Path(path)
        self._file_var.set(self._audio_path.name)
        self._reset_result()

    def _start(self) -> None:
        if self._audio_path is None:
            self._status_var.set("Сначала выберите аудиофайл.")
            return
        if not self._audio_path.exists():
            self._status_var.set("Файл не найден.")
            return

        self._reset_result()
        self._start_btn.configure(state="disabled")
        self._save_btn.configure(state="disabled")

        model_label = self._model_var.get()
        model_size = MODEL_SIZES[model_label]

        self._transcriber.transcribe(
            self._audio_path,
            model_size=model_size,
            on_progress=self._on_progress,
            on_done=self._on_done,
            on_error=self._on_error,
        )

    def _save(self) -> None:
        if self._result is None:
            return
        save_as(self._result.text, parent=self)

    # --------------------------------------------------------- thread callbacks

    def _on_progress(self, value: float, message: str) -> None:
        self.after(0, self._update_progress, value, message)

    def _on_done(self, result: TranscriptionResult) -> None:
        self.after(0, self._update_done, result)

    def _on_error(self, exc: Exception) -> None:
        self.after(0, self._update_error, exc)

    # ----------------------------------------------------------- UI updaters

    def _update_progress(self, value: float, message: str) -> None:
        self._progress.set(value)
        self._status_var.set(message)

    def _update_done(self, result: TranscriptionResult) -> None:
        self._result = result
        self._textbox.delete("1.0", "end")
        self._textbox.insert("1.0", result.text)
        self._lang_var.set(f"Язык: {result.language}")
        self._save_btn.configure(state="normal")
        self._start_btn.configure(state="normal")

    def _update_error(self, exc: Exception) -> None:
        self._status_var.set(f"Ошибка: {exc}")
        self._start_btn.configure(state="normal")

    def _reset_result(self) -> None:
        self._result = None
        self._progress.set(0)
        self._status_var.set("")
        self._lang_var.set("")
        self._textbox.delete("1.0", "end")
        self._save_btn.configure(state="disabled")
