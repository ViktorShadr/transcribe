# TransCribe

Audio transcription application. Converts OGG, M4A (and other formats) to text using OpenAI Whisper. Supports export to TXT, Word (DOCX), and PDF.

## Features
- Supported input: OGG, M4A, MP3, WAV, FLAC, WebM
- Real-time transcription progress display
- Export to TXT, DOCX (Word), PDF
- Runs locally — no internet required for transcription

## Requirements
- Python 3.12+
- ffmpeg

## Setup
```bash
pip install -e .
python -m transcribe
```
