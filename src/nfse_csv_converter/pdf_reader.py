from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def extract_pdf_text(path: str | Path) -> str:
    """Extract text from every page of a text-based PDF."""
    text = "\n".join((page.extract_text() or "").strip() for page in PdfReader(path).pages).strip()
    if not text:
        raise ValueError("PDF sem texto extraível; OCR não é suportado.")
    return text
