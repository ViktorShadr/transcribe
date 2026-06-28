from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from faster_whisper import WhisperModel

SUPPORTED_EXTENSIONS = {".ogg", ".m4a", ".mp3", ".wav", ".flac", ".webm", ".mp4"}

# Maps UI label → faster-whisper model size
MODEL_SIZES = {
    "Tiny (fastest, ~1GB RAM)": "tiny",
    "Base (fast, ~1GB RAM)": "base",
    "Small (balanced, ~2GB RAM)": "small",
    "Medium (accurate, ~5GB RAM)": "medium",
}
DEFAULT_MODEL = "Base (fast, ~1GB RAM)"


@dataclass
class TranscriptionResult:
    text: str
    language: str
    segments: list[dict] = field(default_factory=list)


class Transcriber:
    def __init__(self) -> None:
        self._model: WhisperModel | None = None
        self._model_size: str = ""
        self._lock = threading.Lock()

    def _load_model(self, model_size: str) -> None:
        if self._model is None or self._model_size != model_size:
            self._model = WhisperModel(model_size, device="cpu", compute_type="int8")
            self._model_size = model_size

    def transcribe(
        self,
        audio_path: Path,
        model_size: str = "base",
        on_progress: Callable[[float, str], None] | None = None,
        on_done: Callable[[TranscriptionResult], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Start transcription in a background thread."""
        thread = threading.Thread(
            target=self._run,
            args=(audio_path, model_size, on_progress, on_done, on_error),
            daemon=True,
        )
        thread.start()

    def _run(
        self,
        audio_path: Path,
        model_size: str,
        on_progress: Callable[[float, str], None] | None,
        on_done: Callable[[TranscriptionResult], None] | None,
        on_error: Callable[[Exception], None] | None,
    ) -> None:
        try:
            with self._lock:
                if on_progress:
                    on_progress(0.05, "Загрузка модели…")
                self._load_model(model_size)

            if on_progress:
                on_progress(0.15, "Анализ аудио…")

            segments_iter, info = self._model.transcribe(
                str(audio_path),
                beam_size=5,
                vad_filter=True,
            )

            duration = info.duration or 1.0
            collected: list[dict] = []
            full_text_parts: list[str] = []

            for segment in segments_iter:
                collected.append(
                    {"start": segment.start, "end": segment.end, "text": segment.text}
                )
                full_text_parts.append(segment.text.strip())
                progress = 0.15 + 0.80 * min(segment.end / duration, 1.0)
                if on_progress:
                    on_progress(progress, f"Транскрибация… {segment.end:.1f}s / {duration:.1f}s")

            if on_progress:
                on_progress(1.0, "Готово")

            result = TranscriptionResult(
                text="\n".join(full_text_parts),
                language=info.language,
                segments=collected,
            )
            if on_done:
                on_done(result)

        except Exception as exc:
            if on_error:
                on_error(exc)
