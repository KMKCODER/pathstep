"""Load and retrieve curated RAG documents without a vector database."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

SOURCE_LINE = re.compile(r"^Sources?:\s*(.+)\s*$", re.IGNORECASE | re.MULTILINE)
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\((https?://[^)\s]+)\)")
BARE_URL = re.compile(r"https?://[^\s)>]+")
HEADING = re.compile(r"^#{1,3}\s+(.+?)\s*$", re.MULTILINE)
WORD = re.compile(r"[a-z0-9]+")

STOPWORDS = {
    "a",
    "about",
    "after",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "can",
    "do",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "the",
    "their",
    "this",
    "to",
    "tell",
    "does",
    "what",
    "when",
    "where",
    "which",
    "who",
    "with",
    "you",
    "your",
}

QUERY_ALIASES = {
    "uni": "university",
    "unis": "university",
    "loan": "helsb loan",
    "loans": "helsb loan",
    "bursary": "scholarship tevet",
    "bursaries": "scholarship tevet",
    "funding": "scholarship helsb",
    "take": "takes",
    "tevet": "teveta college",
    "unic": "unicaf university",
    "zaou": "zambian open university",
    "fees": "tuition fees",
    "fee": "tuition fees",
    "deadline": "deadlines intake",
    "deadlines": "deadlines intake",
    "campus": "campuses",
    "architecture": "architecture architect built environment",
    "architect": "architecture architect built environment",
    "mark": "credit",
    "marks": "credits",
}

MIN_RETRIEVAL_SCORE = 1.35  # Drop weak lexical hits so chat can say "I don't know"


@dataclass(frozen=True)
class CorpusChunk:
    """One heading-sized piece of a guidance note, with optional source URL."""

    doc_id: str
    title: str
    source: str
    text: str
    content_type: str = "guidance"
    source_authority: str = "editorial"
    last_verified: str = ""
    review_due: str = ""
    institution: str = ""
    audience: tuple[str, ...] = ("grade_12", "school_leaver")
    status: str = "active"


def tokenize(text: str) -> list[str]:
    """Lowercase tokens with query aliases applied and stopwords removed."""
    expanded = str(text or "").lower()
    for raw, alias in QUERY_ALIASES.items():
        expanded = re.sub(rf"\b{re.escape(raw)}\b", alias, expanded)
    return [token for token in WORD.findall(expanded) if token not in STOPWORDS and len(token) > 1]


def _source_url(raw: str) -> str:
    """Prefer a clickable URL from a Source/Sources line."""
    text = (raw or "").strip()
    if not text:
        return ""
    link = MARKDOWN_LINK.search(text)
    if link:
        return link.group(1).strip()
    url = BARE_URL.search(text)
    if url:
        return url.group(0).rstrip(".,;")
    return text


def _source_from_text(text: str) -> str:
    match = SOURCE_LINE.search(text or "")
    if not match:
        return ""
    return _source_url(match.group(1))


def _default_source(markdown: str) -> str:
    """Use a file-level Source that appears before the first ## section."""
    first_h2 = re.search(r"^##\s+", markdown, re.MULTILINE)
    preamble = markdown[: first_h2.start()] if first_h2 else markdown
    return _source_from_text(preamble)


def _split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split a note on # / ## / ### headings so retrieval can cite one section."""
    matches = list(HEADING.finditer(markdown))
    if not matches:
        body = markdown.strip()
        return [("Guidance note", body)] if body else []

    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
        body = markdown[match.end() : end].strip()
        title = match.group(1).strip()
        if body:
            sections.append((title, body))
    return sections


def load_documents(docs_dir: Path | None = None) -> list[CorpusChunk]:
    """Read PDF, Markdown, HTML, and text files from the corpus directory."""
    from .rag_ingest import ingest_directory

    directory = Path(docs_dir) if docs_dir else Path(settings.DOCUMENTS_DIR)
    return ingest_directory(directory)


def score_chunks(
    question: str,
    corpus: list[CorpusChunk],
    *,
    min_score: float = MIN_RETRIEVAL_SCORE,
    limit: int = 3,
) -> list[tuple[CorpusChunk, float]]:
    """Rank chunks with TF–IDF-style scores; boost title matches."""
    query_tokens = tokenize(question)
    if not corpus or not query_tokens:
        return []

    tokenized = [tokenize(f"{chunk.title} {chunk.text}") for chunk in corpus]
    document_frequency: Counter[str] = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))

    doc_count = len(corpus)
    idf = {
        term: math.log((doc_count + 1) / (document_frequency[term] + 1)) + 1
        for term in document_frequency
    }

    from .rag_metadata import metadata_score_boost

    scored: list[tuple[CorpusChunk, float]] = []
    for chunk, tokens in zip(corpus, tokenized, strict=True):
        term_counts = Counter(tokens)
        score = 0.0
        for term in query_tokens:
            if term not in term_counts:
                continue
            score += idf.get(term, 0.0) * (1.0 + math.log(term_counts[term]))
        if any(term in tokenize(chunk.title) for term in query_tokens):
            title_tokens = set(tokenize(chunk.title))
            overlap = sum(1 for term in query_tokens if term in title_tokens)
            score += 0.6 * max(overlap, 1)  # Heading overlap beats a passing body mention
        score += metadata_score_boost(question, chunk)
        if score >= min_score:
            scored.append((chunk, score))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:limit]


def retrieve_chunks(
    question: str,
    chunks: list[CorpusChunk] | None = None,
    *,
    limit: int = 3,
    min_score: float = MIN_RETRIEVAL_SCORE,
    docs_dir: Path | None = None,
) -> list[tuple[CorpusChunk, float]]:
    """Retrieve chunks: Chroma candidates when available, then lexical ranking."""
    from .rag_guardrails import is_out_of_domain

    if is_out_of_domain(question):
        return []

    corpus = list(chunks) if chunks is not None else load_documents(docs_dir)
    if chunks is None and docs_dir is None:
        from .rag_store import query_chroma

        vector_hits = query_chroma(question, limit=max(limit, 8))
        if vector_hits:
            # Prefer the live file text when Chroma still holds a stale copy
            # of the same heading.
            live = {(item.doc_id, item.title): item for item in corpus}
            seen: set[tuple[str, str, str]] = set()
            merged: list[CorpusChunk] = []
            for item, _score in vector_hits:
                current = live.get((item.doc_id, item.title), item)
                key = (current.doc_id, current.title, current.text[:80])
                if key in seen:
                    continue
                merged.append(current)
                seen.add(key)
            for chunk in corpus:
                key = (chunk.doc_id, chunk.title, chunk.text[:80])
                if key not in seen:
                    merged.append(chunk)
                    seen.add(key)
            corpus = merged

    return score_chunks(question, corpus, min_score=min_score, limit=limit)
