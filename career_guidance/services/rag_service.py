"""RAG service for document-grounded career chat."""

from __future__ import annotations

import os
import re
from pathlib import Path

from django.conf import settings

from .rag_corpus import CorpusChunk, load_documents, retrieve_chunks, tokenize
from .rag_guardrails import (
    ABOUT_ANSWER,
    COLLEGE_ANSWER_CHARS,
    COLLEGE_SCOPE_NOTE,
    HELSB_ANSWER_CHARS,
    HELSB_LOAN_SCOPE_NOTE,
    LAYER_NOTE,
    SCOPE_ANSWER,
    clip_answer,
    clip_question,
    forbid_eligibility_claim,
    is_about_pathstep,
    is_college_question,
    is_greeting,
    is_helsb_loan_question,
    is_internal_chat_title,
    is_out_of_domain,
    limit_matches,
    safe_citation_source,
    sanitize_generated_answer,
    sitting_from_grades,
    sitting_guardrail_text,
    sitting_note_for_chat,
    strip_leading_greeting,
    student_facing_text,
)

UNKNOWN_ANSWER = (
    "I don't know that from the notes I have. "
    "Please check with the school, the university, or an official site "
    "(for example ECZ, HELSB, or the university website)."
)

OUT_OF_SCOPE_ANSWER = (
    "I have no information on that. That question is outside "
    "what I cover. I only answer questions about Zambian Grade 12 careers, "
    "universities, ECZ exam results, and HELSB loans or scholarships."
)

MAX_HISTORY_TURNS = 8
MAX_HISTORY_MESSAGE_CHARS = 400

TABLE_SEPARATOR = re.compile(
    r"^\s*\|?(?:\s*:?-{3,}:?\s*\|){1,}\s*:?-{3,}:?\s*\|?\s*$",
    re.MULTILINE,
)
PROSE_EXCERPT_CHARS = 420
TABLE_EXCERPT_CHARS = 1100


def _looks_like_table(text: str) -> bool:
    """True when the chunk is a markdown table (keep rows, do not flatten to prose)."""
    return "|" in (text or "") and bool(TABLE_SEPARATOR.search(text or ""))


def _trim_markdown_table(text: str, limit: int, question: str = "") -> str:
    """Keep the header and the rows that best match the question, within `limit` chars."""
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""
    if len(text) <= limit or len(lines) < 3:
        return text if len(text) <= limit else "\n".join(lines[:3])

    sep_index = next(
        (index for index, line in enumerate(lines) if TABLE_SEPARATOR.match(line)),
        None,
    )
    if sep_index and sep_index > 0:
        header = lines[sep_index - 1]
        separator = lines[sep_index]
        rows = lines[sep_index + 1 :]
    else:
        header, separator, *rows = lines
    query_tokens = set(tokenize(question)) if question else set()

    def row_score(row: str) -> int:
        return sum(1 for token in tokenize(row) if token in query_tokens)

    chosen: list[tuple[int, str]] = []
    used = len(header) + len(separator) + 2
    ranked = sorted(enumerate(rows), key=lambda item: (-row_score(item[1]), item[0]))
    prefer_matches = bool(query_tokens) and any(row_score(row) > 0 for row in rows)

    for index, row in ranked:
        score = row_score(row)
        if prefer_matches and score == 0 and chosen:
            continue
        extra = len(row) + 1
        if chosen and used + extra > limit:
            continue
        chosen.append((index, row))
        used += extra

    if not chosen:
        chosen = [(0, rows[0])]
    chosen.sort(key=lambda item: item[0])
    return "\n".join([header, separator, *[row for _, row in chosen]])


def _format_chunk_excerpt(chunk: CorpusChunk, question: str = "") -> str:
    """Short excerpt for extractive answers: tables stay tabular, prose is clipped."""
    text = student_facing_text(chunk.text or "")
    if not text:
        return ""
    if _looks_like_table(text):
        heading = f"### {chunk.title}\n\n" if chunk.title else ""
        body = _trim_markdown_table(
            text,
            max(80, TABLE_EXCERPT_CHARS - len(heading)),
            question,
        )
        return f"{heading}{body}".strip()
    if re.search(r"^(#{1,3}\s+|[-*]\s+|\d+\.\s+)", text, re.MULTILINE):
        if len(text) <= 700:
            return text
        return text[:697].rsplit("\n", 1)[0].rstrip() + "…"
    excerpt = " ".join(text.split())
    if len(excerpt) > PROSE_EXCERPT_CHARS:
        excerpt = excerpt[: PROSE_EXCERPT_CHARS - 3].rsplit(" ", 1)[0] + "…"
    return excerpt


def _format_history(history: list[dict] | None) -> str:
    """Short recent-turn transcript for follow-up questions in the same session."""
    if not history:
        return ""
    lines: list[str] = []
    for turn in history[-MAX_HISTORY_TURNS:]:
        role = str(turn.get("role") or "").strip().lower()
        message = " ".join(str(turn.get("message") or "").split())
        if not message:
            continue
        speaker = "Student" if role == "user" else "PathStep"
        if len(message) > MAX_HISTORY_MESSAGE_CHARS:
            message = message[: MAX_HISTORY_MESSAGE_CHARS - 1].rstrip() + "…"
        lines.append(f"{speaker}: {message}")
    if not lines:
        return ""
    return "Recent conversation:\n" + "\n".join(lines)


class RAGService:
    """Retrieve curated notes and generate cited answers.

    Retrieval is hybrid: Chroma (when ingested) plus lexical ranking over
    ingested PDF/Markdown/HTML/text. OpenAI optionally rewrites retrieved notes.
    """

    def __init__(self, docs_dir: Path | None = None):
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.docs_dir = Path(docs_dir) if docs_dir else Path(settings.DOCUMENTS_DIR)

    def is_configured(self) -> bool:
        """True when an OpenAI key is set (LLM rewrite is optional)."""
        return bool(self.api_key)

    def has_corpus(self) -> bool:
        """True when at least one guidance file parsed into chunks."""
        return bool(load_documents(self.docs_dir))

    def build_prompt(
        self,
        question: str,
        grades: dict | None = None,
        matches: list[dict] | None = None,
        passages: list[str] | None = None,
        sitting: dict | None = None,
        history: list[dict] | None = None,
    ) -> str:
        """System-style prompt: retrieved notes plus grades/matches the model must not override."""
        context_parts = []
        guard = sitting_guardrail_text(sitting)
        if guard:
            context_parts.append(
                guard
                + " Do not contradict this sitting classification. "
                "Do not tell the student they qualify for university admission "
                "or a HELSB loan unless this sitting is a School Certificate."
            )
        if grades:
            grade_str = ", ".join(f"{k}: {v}" for k, v in grades.items())
            context_parts.append(f"Student grades: {grade_str}")
        capped = limit_matches(matches)
        if capped:
            match_str = "; ".join(
                str(item.get("career") or item.get("name") or "")
                for item in capped
                if item
            )
            if match_str:
                context_parts.append(f"Top career matches: {match_str}")
        history_block = _format_history(history)
        if history_block:
            context_parts.append(history_block)
        if passages:
            context_parts.append("Retrieved notes:\n" + "\n\n".join(passages))
        context_parts.append(LAYER_NOTE)

        context = "\n".join(context_parts)
        return (
            "You are a helpful career guidance assistant for Zambian Grade 12 students "
            "and their guardians.\n"
            "Write in short, plain sentences. If you use ECZ, HELSB, GCE, or Credits, "
            "add a brief everyday explanation in parentheses.\n"
            "Answer only about Zambian education, careers, and admissions.\n"
            "Use only the retrieved notes. If they are not enough, say you don't know "
            "and suggest checking with the school or university.\n"
            "Do not contradict the rule-based career matches or sitting classification.\n"
            "Do not claim the student is eligible when the rule engine did not.\n"
            "Do not invent scholarships, deadlines, cut-offs, or offers.\n"
            "In official notes, 'GCE credits' means O-Level grades. PathStep 'GCE' "
            "means the sitting is not a School Certificate.\n\n"
            f"{context}\n\n"
            f"Question: {question}"
        )

    def _should_generate(self) -> bool:
        if not self.is_configured():
            return False
        # pytest loads .env; never call a live LLM during automated tests.
        return not os.environ.get("PYTEST_CURRENT_TEST")

    def _citations(self, ranked: list[tuple[CorpusChunk, float]]) -> list[dict]:
        """Deduplicated title + HTTP source for the UI; skip non-URL sources."""
        seen: set[tuple[str, str]] = set()
        citations: list[dict] = []
        for chunk, _score in ranked:
            if is_internal_chat_title(chunk.title):
                continue
            source = safe_citation_source(chunk.source)
            key = (chunk.title, source)
            if key in seen:
                continue
            seen.add(key)
            excerpt = " ".join(student_facing_text(chunk.text or "").split())
            citations.append(
                {
                    "title": chunk.title,
                    "source": source,
                    "excerpt": excerpt[:220],
                    "last_verified": chunk.last_verified,
                    "content_type": chunk.content_type,
                    "source_authority": chunk.source_authority,
                }
            )
        return citations

    def _extractive_answer(
        self,
        ranked: list[tuple[CorpusChunk, float]],
        *,
        question: str,
        matches: list[dict] | None = None,
        sitting: dict | None = None,
    ) -> str:
        """Answer from retrieved chunks when the LLM is off, failing, or unsafe."""
        parts: list[str] = []
        guard = sitting_note_for_chat(sitting)
        if guard:
            parts.append(guard)
        capped = limit_matches(matches)
        if capped:
            names = [
                str(item.get("career") or item.get("name") or "").strip()
                for item in capped[:3]
                if item
            ]
            names = [name for name in names if name]
            if names:
                parts.append(
                    "Your career matches include "
                    + ", ".join(names)
                    + ". Those cards are not an admission offer."
                )

        used_table = False
        for chunk, _score in ranked[:2]:
            if is_internal_chat_title(chunk.title):
                continue
            if _looks_like_table(chunk.text or ""):
                if used_table:
                    continue
                used_table = True
            excerpt = _format_chunk_excerpt(chunk, question)
            if excerpt:
                parts.append(excerpt)

        parts.append("Check the official website before you apply.")
        return "\n\n".join(parts)

    def _tevet_ranked(self) -> list[tuple[CorpusChunk, float]]:
        """All TEVET/college notes, in file order, for college-scope answers."""
        return [
            (chunk, 1.0)
            for chunk in load_documents(self.docs_dir)
            if chunk.doc_id == "teveta-colleges-and-skills"
        ]

    def _helsb_loan_ranked(self) -> list[tuple[CorpusChunk, float]]:
        """All HELSB student-loan notes, in file order."""
        return [
            (chunk, 1.0)
            for chunk in load_documents(self.docs_dir)
            if chunk.doc_id == "helsb-student-loans"
        ]

    def _helsb_loan_answer(
        self,
        ranked: list[tuple[CorpusChunk, float]],
        *,
        sitting: dict | None = None,
        matches: list[dict] | None = None,
    ) -> str:
        """Scope note plus the full HELSB loan corpus PathStep actually has."""
        parts: list[str] = [HELSB_LOAN_SCOPE_NOTE]
        guard = sitting_note_for_chat(sitting)
        if guard:
            parts.append(guard)
        capped = limit_matches(matches)
        if capped:
            names = [
                str(item.get("career") or item.get("name") or "").strip()
                for item in capped[:3]
                if item
            ]
            names = [name for name in names if name]
            if names:
                parts.append(
                    "Your career matches include "
                    + ", ".join(names)
                    + ". Those cards are not an admission offer."
                )
        for chunk, _score in ranked:
            if is_internal_chat_title(chunk.title):
                continue
            body = student_facing_text(chunk.text or "")
            if not body:
                continue
            title = (chunk.title or "").strip()
            parts.append(f"### {title}\n\n{body}" if title else body)
        parts.append("Check the current advert on helsb.gov.zm before you apply.")
        return "\n\n".join(parts)

    def _college_tevet_answer(
        self,
        ranked: list[tuple[CorpusChunk, float]],
        *,
        sitting: dict | None = None,
    ) -> str:
        """Limitation note plus the full TEVET corpus PathStep actually has."""
        parts: list[str] = [COLLEGE_SCOPE_NOTE]
        guard = sitting_note_for_chat(sitting)
        if guard:
            parts.append(guard)
        for chunk, _score in ranked:
            if is_internal_chat_title(chunk.title):
                continue
            body = student_facing_text(chunk.text or "")
            if not body:
                continue
            title = (chunk.title or "").strip()
            parts.append(f"### {title}\n\n{body}" if title else body)
        parts.append("Confirm the current college advert with TEVETA or the college before you apply.")
        return "\n\n".join(parts)

    def _generate_answer(self, prompt: str) -> str | None:
        """Optional OpenAI rewrite; returns None on missing SDK, errors, or empty text."""
        try:
            from openai import OpenAI
        except ImportError:
            return None

        try:
            client_kwargs = {"api_key": self.api_key}
            base_url = getattr(settings, "OPENAI_BASE_URL", "") or ""
            if base_url:
                client_kwargs["base_url"] = base_url
                if "openrouter.ai" in base_url:
                    client_kwargs["default_headers"] = {
                        "HTTP-Referer": "http://127.0.0.1:8000",
                        "X-Title": "PathStep",
                    }
            client = OpenAI(**client_kwargs)
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Answer from the retrieved PathStep notes only. "
                            "Write for Grade 12 students and guardians in short, plain sentences. "
                            "If you use ECZ, HELSB, or GCE, explain the term briefly. "
                            "If unsure, say you don't know. Do not invent scholarships, "
                            "deadlines, or eligibility. Never override the rule engine."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,  # Low temperature: stay close to retrieved notes
                max_tokens=400,
            )
            text = (response.choices[0].message.content or "").strip()
            return text or None
        except Exception:
            return None

    def chat(
        self,
        question: str,
        grades: dict | None = None,
        matches: list[dict] | None = None,
        history: list[dict] | None = None,
    ) -> dict:
        """Generate a RAG response, or a fixed reply for greetings and about-PathStep."""
        question = clip_question(question)
        remainder = strip_leading_greeting(question)
        if is_about_pathstep(question) or is_about_pathstep(remainder):
            return {"answer": ABOUT_ANSWER, "citations": []}
        if is_greeting(question) or is_greeting(remainder):
            return {"answer": SCOPE_ANSWER, "citations": []}
        question = remainder
        sitting = sitting_from_grades(grades)
        capped_matches = limit_matches(matches) if matches is not None else None
        block_claims = forbid_eligibility_claim(sitting, matches)

        if is_college_question(question):
            tevet = self._tevet_ranked()
            if tevet:
                return {
                    "answer": clip_answer(
                        student_facing_text(
                            self._college_tevet_answer(tevet, sitting=sitting)
                        ),
                        limit=COLLEGE_ANSWER_CHARS,
                    ),
                    "citations": self._citations(tevet),
                }

        if is_helsb_loan_question(question):
            helsb = self._helsb_loan_ranked()
            if helsb:
                return {
                    "answer": clip_answer(
                        student_facing_text(
                            self._helsb_loan_answer(
                                helsb,
                                sitting=sitting,
                                matches=capped_matches,
                            )
                        ),
                        limit=HELSB_ANSWER_CHARS,
                    ),
                    "citations": self._citations(helsb),
                }

        ranked = retrieve_chunks(question, docs_dir=self.docs_dir)
        if not ranked:
            # No supporting notes: refuse rather than guess (especially off-domain).
            if is_out_of_domain(question):
                return {"answer": OUT_OF_SCOPE_ANSWER, "citations": []}
            extra = ""
            if capped_matches:
                extra = " Your career matches above are still available."
            answer = UNKNOWN_ANSWER + extra
            if block_claims:
                guard = sitting_note_for_chat(sitting)
                if guard:
                    answer = f"{guard} {UNKNOWN_ANSWER}"
            return {"answer": answer, "citations": []}

        citations = self._citations(ranked)
        passages = [f"{chunk.title}: {chunk.text}" for chunk, _score in ranked]
        prompt = self.build_prompt(
            question,
            grades=grades,
            matches=capped_matches,
            passages=passages,
            sitting=sitting,
            history=history,
        )

        answer = None
        if self._should_generate():
            answer = sanitize_generated_answer(
                self._generate_answer(prompt),
                forbid_eligibility=block_claims,
            )
        if not answer:
            answer = self._extractive_answer(
                ranked,
                question=question,
                matches=capped_matches,
                sitting=sitting,
            )

        return {
            "answer": clip_answer(student_facing_text(answer)),
            "citations": citations,
        }
