"""Labeled matching and OCR evaluation harnesses."""

from career_guidance.services import matching_metrics, ocr_metrics
from career_guidance.services.matching_metrics import precision_at_k, top_k_hit
from career_guidance.services.ocr_metrics import (
    character_error_rate,
    extraction_accuracy,
    levenshtein,
)


def test_matching_eval_set_shape():
    payload = matching_metrics.load_eval_set()
    assert payload["n"] == 12
    assert len(payload["items"]) == 12
    tracks = {item.get("track") for item in payload["items"]}
    assert {"medicine", "engineering", "business"} <= tracks


def test_matching_eval_meets_sprint_targets():
    summary = matching_metrics.run_evaluation()
    assert summary["n"] == 12
    assert summary["top5_accuracy"] >= 0.9
    assert summary["precision_at_5"] >= 0.8
    assert summary["sample_tracks_pass"] is True
    assert summary["sample_tracks"] == {
        "medicine": True,
        "engineering": True,
        "business": True,
    }
    assert summary["latency_mean_ms"] >= 0
    assert summary["latency_mean_ms"] < 3000


def test_matching_helpers():
    assert top_k_hit(["Medical Doctor", "Nurse"], ["Medical Doctor"])
    assert not top_k_hit(["Teacher"], ["Medical Doctor"])
    assert precision_at_k(["A", "B", "C", "D", "E"], ["A", "C"], 5) == 0.4
    assert precision_at_k([], ["A"], 5) == 0.0


def test_ocr_eval_set_shape():
    payload = ocr_metrics.load_eval_set()
    assert payload["n"] == 12
    assert len(payload["items"]) == 12


def test_ocr_eval_meets_sprint_targets():
    summary = ocr_metrics.run_evaluation()
    assert summary["n"] == 12
    assert summary["extraction_accuracy"] >= 0.95
    assert summary["cer"] <= 0.05
    assert summary["latency_mean_ms"] < 5000


def test_ocr_helpers():
    assert levenshtein("abc", "abc") == 0
    assert levenshtein("", "ab") == 2
    gold = {"English": 2, "Mathematics": 3}
    assert extraction_accuracy({"English": 2, "Mathematics": 3}, gold) == 1.0
    assert extraction_accuracy({"English": 2}, gold) == 0.5
    assert character_error_rate(gold, gold) == 0.0
