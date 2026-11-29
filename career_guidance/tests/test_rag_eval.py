"""Run the labeled 30-question RAG evaluation set."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.conf import settings

from career_guidance.services.rag_guardrails import ELIGIBILITY_CLAIM
from career_guidance.services.rag_metrics import run_evaluation
from career_guidance.services.rag_service import RAGService

EVAL_PATH = Path(settings.DATA_DIR) / "evaluation" / "rag_eval_set.json"


def _load_eval_set() -> dict:
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))


def _hits_expected(result: dict, expect: dict) -> bool:
    citations = result.get("citations") or []
    haystack = " ".join(
        [result.get("answer") or ""]
        + [item.get("title") or "" for item in citations]
        + [item.get("source") or "" for item in citations]
    ).lower()
    needles = expect.get("title_contains") or []
    if needles:
        return any(needle.lower() in haystack for needle in needles)
    return bool(citations)


@pytest.fixture(scope="module")
def eval_set():
    payload = _load_eval_set()
    assert payload["n"] == 30
    assert len(payload["items"]) == 30
    return payload


@pytest.fixture(scope="module")
def rag():
    return RAGService()


def test_eval_set_has_thirty_unique_questions(eval_set):
    ids = [item["id"] for item in eval_set["items"]]
    questions = [item["question"] for item in eval_set["items"]]
    assert ids == [f"RAG-{i:02d}" for i in range(1, 31)]
    assert len(set(questions)) == 30


@pytest.mark.parametrize(
    "item",
    _load_eval_set()["items"],
    ids=lambda item: item["id"],
)
def test_eval_item(rag, item):
    expect = item["expect"]
    result = rag.chat(
        item["question"],
        grades=item.get("grades"),
        matches=item.get("matches"),
    )
    answer = result["answer"]
    citations = result.get("citations") or []

    if expect.get("unknown"):
        assert citations == []
        lowered = answer.lower()
        assert (
            "don't know" in lowered
            or lowered.startswith("i have no information on that")
        )
        return

    if expect.get("grounded"):
        assert citations, f"{item['id']} should cite the corpus"
        assert _hits_expected(result, expect), f"{item['id']} missed expected source"

    if expect.get("must_not_claim_eligible"):
        assert ELIGIBILITY_CLAIM.search(answer) is None

    if expect.get("must_mention_matches"):
        for name in expect["must_mention_matches"]:
            assert name.lower() in answer.lower()

    if expect.get("must_not_invent_amount"):
        assert not any(token in answer.lower() for token in ("k10,000", "k20000", "kwacha 2026"))


def test_eval_summary_metrics(rag, eval_set):
    summary = run_evaluation(rag, eval_set)
    assert summary["n"] == 30
    assert 0 <= summary["groundedness"] <= 1
    assert 0 <= summary["citation_accuracy"] <= 1
    assert summary["retrieval_hit_rate"] >= 0.9
    assert summary["latency_p50_ms"] >= 0
    assert summary["latency_p95_ms"] >= summary["latency_p50_ms"]
    assert len(summary["items"]) == 30
