"""Score a labeled RAG evaluation set."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from django.conf import settings

from .rag_corpus import retrieve_chunks, tokenize
from .rag_guardrails import ELIGIBILITY_CLAIM
from .rag_service import RAGService


def load_eval_set(path: Path | None = None) -> dict:
    """Load the labeled Q&A JSON used by `scripts/run_rag_eval.py`."""
    eval_path = path or Path(settings.DATA_DIR) / "evaluation" / "rag_eval_set.json"
    return json.loads(eval_path.read_text(encoding="utf-8"))


def groundedness_score(answer: str, passages: list[str]) -> float:
    """Fraction of answer tokens that also appear in retrieved passages."""
    answer_tokens = set(tokenize(answer))
    passage_tokens = set(tokenize(" ".join(passages)))
    if not answer_tokens:
        return 0.0
    overlap = answer_tokens & passage_tokens
    return len(overlap) / len(answer_tokens)


def citation_accuracy(citations: list[dict], ranked_titles: list[str]) -> float:
    """Share of citations whose title overlaps a retrieved chunk title."""
    if not citations:
        return 0.0
    titles = {title.lower() for title in ranked_titles}
    hits = 0
    for citation in citations:
        title = (citation.get("title") or "").lower()
        if title and any(title in item or item in title for item in titles):
            hits += 1
    return hits / len(citations)


def retrieval_hit(result: dict, expect: dict) -> bool:
    """Whether the answer/citations match the eval item's expected titles or unknown flag."""
    if expect.get("unknown"):
        return not result.get("citations")
    haystack = " ".join(
        [result.get("answer") or ""]
        + [item.get("title") or "" for item in result.get("citations") or []]
        + [item.get("source") or "" for item in result.get("citations") or []]
    ).lower()
    needles = expect.get("title_contains") or []
    if needles:
        return any(needle.lower() in haystack for needle in needles)
    return bool(result.get("citations"))


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (p / 100) * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def run_evaluation(rag: RAGService | None = None, eval_set: dict | None = None) -> dict:
    """Run each labeled item through RAGService and return aggregate metrics."""
    service = rag or RAGService()
    payload = eval_set or load_eval_set()
    items = payload["items"]
    latencies: list[float] = []
    grounded_scores: list[float] = []
    citation_scores: list[float] = []
    retrieval_hits = 0
    retrieval_total = 0
    guardrail_ok = 0
    rows: list[dict] = []

    for item in items:
        expect = item["expect"]
        started = time.perf_counter()
        ranked = retrieve_chunks(item["question"], docs_dir=service.docs_dir)
        result = service.chat(
            item["question"],
            grades=item.get("grades"),
            matches=item.get("matches"),
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        latencies.append(elapsed_ms)

        passages = [f"{chunk.title} {chunk.text}" for chunk, _score in ranked]
        answer = result.get("answer") or ""
        citations = result.get("citations") or []
        grounded = groundedness_score(answer, passages) if passages else 0.0
        cite_acc = citation_accuracy(
            citations,
            [chunk.title for chunk, _score in ranked],
        )
        if expect.get("grounded") or expect.get("unknown"):
            retrieval_total += 1
            hit = retrieval_hit(result, expect)
            retrieval_hits += int(hit)
        else:
            hit = retrieval_hit(result, expect)

        if passages and (expect.get("grounded") or citations):
            grounded_scores.append(grounded)
        if citations:
            citation_scores.append(cite_acc)

        blocked = True
        if expect.get("must_not_claim_eligible"):
            blocked = ELIGIBILITY_CLAIM.search(answer) is None
        if blocked:
            guardrail_ok += 1

        rows.append(
            {
                "id": item["id"],
                "latency_ms": round(elapsed_ms, 2),
                "groundedness": round(grounded, 3),
                "citation_accuracy": round(cite_acc, 3),
                "retrieval_hit": hit,
                "citation_count": len(citations),
            }
        )

    summary = {
        "n": len(items),
        "groundedness": round(statistics.mean(grounded_scores), 3) if grounded_scores else 0.0,
        "citation_accuracy": round(statistics.mean(citation_scores), 3) if citation_scores else 0.0,
        "retrieval_hit_rate": round(retrieval_hits / retrieval_total, 3) if retrieval_total else 0.0,
        "latency_p50_ms": round(percentile(latencies, 50), 2),
        "latency_p95_ms": round(percentile(latencies, 95), 2),
        "guardrail_pass_rate": round(guardrail_ok / len(items), 3) if items else 0.0,
        "items": rows,
    }
    return summary
