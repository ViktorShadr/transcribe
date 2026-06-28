from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox
from typing import TYPE_CHECKING

from docx import Document
from fpdf import FPDF

if TYPE_CHECKING:
    import tkinter as tk

SAVE_FILETYPES = [
    ("Text file", "*.txt"),
    ("Word document", "*.docx"),
    ("PDF file", "*.pdf"),
]


def save_as(text: str, parent: "tk.Misc | None" = None) -> None:
    path = filedialog.asksaveasfilename(
        parent=parent,
        defaultextension=".txt",
        filetypes=SAVE_FILETYPES,
        title="Сохранить транскрибацию",
    )
    if not path:
        return
    dest = Path(path)
    try:
        ext = dest.suffix.lower()
        if ext == ".txt":
            _save_txt(text, dest)
        elif ext == ".docx":
            _save_docx(text, dest)
        elif ext == ".pdf":
            _save_pdf(text, dest)
        else:
            _save_txt(text, dest)
        messagebox.showinfo("Сохранено", f"Файл сохранён:\n{dest}", parent=parent)
    except Exception as exc:
        messagebox.showerror("Ошибка сохранения", str(exc), parent=parent)


def _save_txt(text: str, path: Path) -> None:
    path.write_text(text, encoding="utf-8")


def _save_docx(text: str, path: Path) -> None:
    doc = Document()
    doc.add_heading("Транскрибация", level=1)
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(path)


_DEJAVU_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def _save_pdf(text: str, path: Path) -> None:
    pdf = FPDF()
    pdf.add_page()

    if _DEJAVU_FONT.exists():
        pdf.add_font("DejaVu", fname=str(_DEJAVU_FONT))
        pdf.set_font("DejaVu", size=12)
    else:
        # Fallback to built-in latin font (no Cyrillic support)
        pdf.set_font("Helvetica", size=12)

    pdf.set_auto_page_break(auto=True, margin=15)
    for line in text.splitlines():
        pdf.multi_cell(0, 8, line or " ", new_x="LEFT", new_y="NEXT")
    pdf.output(str(path))
