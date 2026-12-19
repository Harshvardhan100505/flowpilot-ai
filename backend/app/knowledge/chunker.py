import io
import re
from typing import List

from app.core.exceptions import AppError


def extract_text_from_bytes(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="replace")
        return text.strip()

    if lower.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise AppError(
                "PDF extraction dependency (pypdf) is not installed on the server.",
                status_code=503,
                code="missing_dependency",
            ) from exc

        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
            return "\n\n".join(p for p in pages if p).strip()
        except Exception as exc:
            raise AppError(f"Failed to parse PDF document: {exc}", status_code=400, code="pdf_parse_error") from exc

    raise AppError(
        "Unsupported file type. Only PDF (.pdf) and plain text (.txt, .md) files are allowed.",
        status_code=400,
        code="unsupported_file_type",
    )


def chunk_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> List[str]:
    cleaned = re.sub(r"\r\n", "\n", text).strip()
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    if not cleaned:
        return []

    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    step = max(chunk_size - chunk_overlap, 1)
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        slice_text = cleaned[start:end]

        # Try to break neatly on paragraph or sentence boundary
        if end < len(cleaned):
            para_break = slice_text.rfind("\n\n")
            sentence_break = max(slice_text.rfind(". "), slice_text.rfind(".\n"))
            boundary = max(para_break, sentence_break)
            if boundary > chunk_size * 0.45:
                end = start + boundary + 1
                slice_text = cleaned[start:end]

        chunk = slice_text.strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = max(end - chunk_overlap, start + 1)

    return chunks
