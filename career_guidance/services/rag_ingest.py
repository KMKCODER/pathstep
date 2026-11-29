"""Parse and chunk PDF, Markdown, HTML, and text files for RAG ingest."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

from .rag_corpus import (
    SOURCE_LINE,
    CorpusChunk,
    _default_source,
    _source_from_text,
    _split_sections,
)
from .rag_metadata import chunk_fields, extract_file_metadata

SUPPORTED_SUFFIXES = {".md", ".txt", ".html", ".htm", ".pdf"}
MAX_CHUNK_CHARS = 1400
CHUNK_OVERLAP = 160


class _HTMLTextExtractor(HTMLParser):
    """Strip scripts/styles and keep headings as markdown-ish text for chunking."""
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip += 1
        if tag in {"h1", "h2", "h3", "p", "li", "br", "tr"}:
            self.parts.append("\n")
        if tag in {"h1", "h2", "h3"}:
            hashes = {"h1": "# ", "h2": "## ", "h3": "### "}[tag]
            self.parts.append(hashes)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip = max(0, self._skip - 1)
        if tag in {"h1", "h2", "h3", "p", "li"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def extract_text_from_pdf(path: Path) -> str:
    """Embedded PDF text only (scanned PDFs with no text layer return empty)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""


def extract_text_from_html(raw: str) -> str:
    """HTML → heading/paragraph text for the same chunker as Markdown."""
    parser = _HTMLTextExtractor()
    parser.feed(raw or "")
    text = "".join(parser.parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_text(path: Path) -> str:
    """Dispatch by suffix: PDF, HTML, or UTF-8 text/Markdown."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(path)
    raw = path.read_text(encoding="utf-8", errors="replace")
    if suffix in {".html", ".htm"}:
        return extract_text_from_html(raw)
    return raw


def _split_long_text(title: str, body: str) -> list[tuple[str, str]]:
    """Split oversized sections; keep markdown tables intact (do not wrap rows)."""
    if "|" in (body or "") and "---" in (body or ""):
        # Tables lose meaning if split mid-row.
        return [(title, body.strip())] if body.strip() else []
    text = " ".join((body or "").split())
    if len(text) <= MAX_CHUNK_CHARS:
        return [(title, body.strip())] if body.strip() else []

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", body) if part.strip()]
    if not paragraphs:
        paragraphs = [text]

    chunks: list[tuple[str, str]] = []
    current = ""
    part = 1
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
            continue
        if current:
            chunks.append((f"{title} ({part})", current))
            part += 1
            overlap = current[-CHUNK_OVERLAP:] if len(current) > CHUNK_OVERLAP else current
            current = f"{overlap}\n\n{paragraph}".strip()
        else:
            start = 0
            while start < len(paragraph):
                piece = paragraph[start : start + MAX_CHUNK_CHARS]
                chunks.append((f"{title} ({part})", piece))
                part += 1
                start += MAX_CHUNK_CHARS - CHUNK_OVERLAP
            current = ""
    if current:
        chunks.append((f"{title} ({part})" if part > 1 else title, current))
    return chunks


def chunk_document(path: Path, text: str) -> list[CorpusChunk]:
    """Heading sections → CorpusChunks, inheriting file-level Source URLs."""
    remainder, file_meta = extract_file_metadata(text)
    default_source = _default_source(remainder)
    chunks: list[CorpusChunk] = []
    for title, body in _split_sections(remainder):
        source = _source_from_text(body) or default_source
        cleaned = SOURCE_LINE.sub("", body).strip()
        if not cleaned:
            continue
        for chunk_title, chunk_body in _split_long_text(title, cleaned):
            chunks.append(
                CorpusChunk(
                    doc_id=path.stem,
                    title=chunk_title,
                    source=source,
                    text=chunk_body,
                    **chunk_fields(
                        doc_id=path.stem,
                        title=chunk_title,
                        source=source,
                        text=chunk_body,
                        file_meta=file_meta,
                    ),
                )
            )
    return chunks


def ingest_career_chunks() -> list[CorpusChunk]:
    """Turn zambian_careers.json into RAG chunks so chat can describe listed careers."""
    from .career_data import load_careers

    careers = load_careers()
    chunks: list[CorpusChunk] = []
    if not careers:
        return chunks

    by_field: dict[str, list[str]] = {}
    for career in careers:
        field = str(career.get("career_field") or "Other").strip() or "Other"
        name = str(career.get("career") or "").strip()
        if name:
            by_field.setdefault(field, []).append(name)

        subjects = career.get("subjects_required") or list(
            (career.get("required_subjects") or {}).keys()
        )
        institutions = career.get("institutions") or []
        scholarships = career.get("scholarships") or []
        subject_text = ", ".join(str(item) for item in subjects) or "not listed"
        institution_text = ", ".join(str(item) for item in institutions) or "not listed"
        funding_text = ", ".join(str(item) for item in scholarships) or "not listed"
        article = "an" if field[:1].lower() in "aeiou" else "a"
        body = (
            f"{name} is {article} {field} career. "
            f"{career.get('description') or ''}\n\n"
            f"Typical subjects: {subject_text}. "
            f"Typical Grade 12 floor: {career.get('minimum_grade') or 'not listed'}. "
            f"Example institutions: {institution_text}. "
            f"Typical salary range: {career.get('salary_range_zmw') or 'not listed'}. "
            f"{career.get('salary_note') or ''}\n\n"
            f"Possible funding mentioned: {funding_text}. "
            "This is not a funding award or an admission offer."
        )
        career_title = f"Career: {name}"
        career_text = body.strip()
        chunks.append(
            CorpusChunk(
                doc_id="zambian_careers",
                title=career_title,
                source="",
                text=career_text,
                **chunk_fields(
                    doc_id="zambian_careers",
                    title=career_title,
                    source="",
                    text=career_text,
                ),
            )
        )

    field_lines = [
        f"{field}: {', '.join(names)}." for field, names in sorted(by_field.items())
    ]
    overview_title = "Career fields"
    overview_text = (
        "These career notes describe typical work, subjects, example institutions, "
        "and a typical salary band. They are not an admission, a job, or a HELSB decision.\n\n"
        + "\n".join(field_lines)
    )
    chunks.insert(
        0,
        CorpusChunk(
            doc_id="zambian_careers",
            title=overview_title,
            source="",
            text=overview_text,
            **chunk_fields(
                doc_id="zambian_careers",
                title=overview_title,
                source="",
                text=overview_text,
            ),
        ),
    )
    return chunks


def ingest_directory(docs_dir: Path) -> list[CorpusChunk]:
    """Parse supported files and return RAG chunks."""
    if not docs_dir.exists():
        return []
    chunks: list[CorpusChunk] = []
    files = sorted(
        path
        for path in docs_dir.iterdir()
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_SUFFIXES
        and path.name != ".gitkeep"
    )
    for path in files:
        text = extract_text(path)
        if not text.strip():
            continue
        chunks.extend(chunk_document(path, text))
    from django.conf import settings

    if Path(docs_dir).resolve() == Path(settings.DOCUMENTS_DIR).resolve():
        chunks.extend(ingest_career_chunks())
    return chunks
