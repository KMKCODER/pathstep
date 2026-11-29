"""Score a labeled career-matching evaluation set."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from django.conf import settings

from .career_engine import CareerRecommendationEngine

TRACKS = ("medicine", "engineering", "business")


def load_eval_set(path: Path | None = None) -> dict:
    """Load labeled grade profiles used by `scripts/run_matching_eval.py`."""
    eval_path = path or Path(settings.DATA_DIR) / "evaluation" / "matching_eval_set.json"
    return json.loads(eval_path.read_text(encoding="utf-8"))


def _top_names(matches: list[dict], k: int = 5) -> list[str]:
    return [str(item.get("career") or "") for item in matches[:k]]


def precision_at_k(predicted: list[str], relevant: list[str], k: int = 5) -> float:
    """Share of the top-k predictions that are in the labeled relevant set."""
    if k <= 0:
        return 0.0
    relevant_set = {name.lower() for name in relevant if name}
    hits = sum(1 for name in predicted[:k] if name.lower() in relevant_set)
    return hits / k


def top_k_hit(predicted: list[str], expected: list[str], k: int = 5) -> bool:
    """True when at least one expected career appears in the top-k list."""
    top = {name.lower() for name in predicted[:k] if name}
    return any(name.lower() in top for name in expected if name)


def run_evaluation(
    engine: CareerRecommendationEngine | None = None,
    eval_set: dict | None = None,
    top_k: int = 5,
) -> dict:
    """Run each labeled profile through the engine and return aggregate metrics."""
    service = engine or CareerRecommendationEngine()
    payload = eval_set or load_eval_set()
    items = payload["items"]
    latencies: list[float] = []
    topk_hits = 0
    precisions: list[float] = []
    track_results: dict[str, bool] = {}
    rows: list[dict] = []

    for item in items:
        started = time.perf_counter()
        matches = service.recommend(item.get("grades") or {}, top_n=top_k)
        elapsed_ms = (time.perf_counter() - started) * 1000
        latencies.append(elapsed_ms)

        predicted = _top_names(matches, top_k)
        expected = item.get("expected_in_top5") or []
        relevant = item.get("relevant") or expected
        hit = top_k_hit(predicted, expected, top_k)
        p_at_k = precision_at_k(predicted, relevant, top_k)
        topk_hits += int(hit)
        precisions.append(p_at_k)

        track = item.get("track")
        if track in TRACKS:
            track_results[track] = hit

        rows.append(
            {
                "id": item["id"],
                "track": track,
                "top5": predicted,
                "top5_hit": hit,
                "precision_at_5": round(p_at_k, 3),
                "latency_ms": round(elapsed_ms, 2),
            }
        )

    tracks_pass = all(track_results.get(name) for name in TRACKS)
    return {
        "n": len(items),
        "top5_accuracy": round(topk_hits / len(items), 3) if items else 0.0,
        "precision_at_5": round(statistics.mean(precisions), 3) if precisions else 0.0,
        "sample_tracks": {name: bool(track_results.get(name)) for name in TRACKS},
        "sample_tracks_pass": tracks_pass,
        "latency_mean_ms": round(statistics.mean(latencies), 2) if latencies else 0.0,
        "items": rows,
    }
