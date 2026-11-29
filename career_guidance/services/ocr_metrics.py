"""Score a labeled OCR / grade-parser evaluation set."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from django.conf import settings

from .ocr_service import OCRService


def load_eval_set(path: Path | None = None) -> dict:
    """Load synthetic slip transcripts used by `scripts/run_ocr_eval.py`."""
    eval_path = path or Path(settings.DATA_DIR) / "evaluation" / "ocr_eval_set.json"
    return json.loads(eval_path.read_text(encoding="utf-8"))


def levenshtein(left: str, right: str) -> int:
    """Classic edit distance for character error rate."""
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    previous = list(range(len(right) + 1))
    for i, char_l in enumerate(left, start=1):
        current = [i]
        for j, char_r in enumerate(right, start=1):
            insert = current[j - 1] + 1
            delete = previous[j] + 1
            replace = previous[j - 1] + (char_l != char_r)
            current.append(min(insert, delete, replace))
        previous = current
    return previous[-1]


def serialize_grades(grades: dict[str, int]) -> str:
    """Stable subject:grade lines for CER."""
    return "\n".join(f"{subject}:{grade}" for subject, grade in sorted(grades.items()))


def extraction_accuracy(predicted: dict[str, int], expected: dict[str, int]) -> float:
    """Share of expected subject–grade pairs recovered exactly."""
    if not expected:
        return 1.0 if not predicted else 0.0
    hits = sum(
        1
        for subject, grade in expected.items()
        if predicted.get(subject) == grade
    )
    return hits / len(expected)


def character_error_rate(predicted: dict[str, int], expected: dict[str, int]) -> float:
    """Edit distance between serialized maps, divided by expected length."""
    gold = serialize_grades(expected)
    if not gold:
        return 0.0 if not predicted else 1.0
    return levenshtein(serialize_grades(predicted), gold) / len(gold)


def run_evaluation(
    ocr: OCRService | None = None,
    eval_set: dict | None = None,
) -> dict:
    """Parse each labeled transcript and return accuracy, CER, and latency."""
    service = ocr or OCRService()
    payload = eval_set or load_eval_set()
    items = payload["items"]
    latencies: list[float] = []
    accuracies: list[float] = []
    cers: list[float] = []
    rows: list[dict] = []

    for item in items:
        text = item.get("text") or ""
        expected = {str(k): int(v) for k, v in (item.get("expected") or {}).items()}
        started = time.perf_counter()
        predicted = service.parse_grades_from_text(text)
        elapsed_ms = (time.perf_counter() - started) * 1000
        latencies.append(elapsed_ms)

        acc = extraction_accuracy(predicted, expected)
        cer = character_error_rate(predicted, expected)
        accuracies.append(acc)
        cers.append(cer)
        rows.append(
            {
                "id": item["id"],
                "accuracy": round(acc, 3),
                "cer": round(cer, 3),
                "latency_ms": round(elapsed_ms, 2),
                "predicted": predicted,
            }
        )

    return {
        "n": len(items),
        "extraction_accuracy": round(statistics.mean(accuracies), 3) if accuracies else 0.0,
        "cer": round(statistics.mean(cers), 3) if cers else 0.0,
        "latency_mean_ms": round(statistics.mean(latencies), 2) if latencies else 0.0,
        "notes": payload.get("notes", ""),
        "items": rows,
    }
