"""Extract plain text from uploaded files of various formats.

Supported: PDF, DOCX, TXT/MD/CSV and common image formats (via optional OCR).
Everything degrades gracefully — a file we cannot read still gets stored and
indexed on its filename so it is never lost.
"""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger("memoryverse.extraction")

TEXT_EXTS = {".txt", ".md", ".markdown", ".csv", ".json", ".log", ".rtf"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".gif"}


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            return _extract_pdf(path)
        if ext == ".docx":
            return _extract_docx(path)
        if ext in TEXT_EXTS:
            return path.read_text(encoding="utf-8", errors="ignore")
        if ext in IMAGE_EXTS:
            return _extract_image(path)
    except Exception as exc:
        logger.warning("Extraction failed for %s: %s", path.name, exc)
    return ""


def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    text = "\n".join(parts).strip()

    # Scanned PDF with no embedded text — try OCR on rendered pages if possible.
    if len(text) < 20:
        ocr = _ocr_pdf(path)
        if ocr:
            return ocr
    return text


def _extract_docx(path: Path) -> str:
    import docx

    doc = docx.Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts).strip()


def _extract_image(path: Path) -> str:
    try:
        import pytesseract
        from PIL import Image

        return pytesseract.image_to_string(Image.open(path)).strip()
    except Exception as exc:
        logger.info("OCR unavailable for %s (%s). Storing without text.", path.name, exc)
        return ""


def _ocr_pdf(path: Path) -> str:
    # Best-effort: only works if pdf2image + tesseract are installed.
    try:
        import pytesseract
        from pdf2image import convert_from_path

        images = convert_from_path(str(path))
        return "\n".join(pytesseract.image_to_string(img) for img in images).strip()
    except Exception:
        return ""
