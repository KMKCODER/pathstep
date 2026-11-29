#!/usr/bin/env python
"""Score labeled grade profiles: Top-5 accuracy, Precision@5, track pass, latency."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "career_guidance_project.settings")

import django  # noqa: E402

django.setup()

from career_guidance.services.matching_metrics import run_evaluation  # noqa: E402


def main() -> int:
    summary = run_evaluation()
    out = ROOT / "data" / "evaluation" / "matching_eval_results.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    tracks = summary["sample_tracks"]
    print(
        "Matching eval "
        f"n={summary['n']}  "
        f"top5={summary['top5_accuracy']:.3f}  "
        f"p@5={summary['precision_at_5']:.3f}  "
        f"tracks={sum(tracks.values())}/3  "
        f"latency_mean={summary['latency_mean_ms']:.1f}ms"
    )
    for item in summary["items"]:
        mark = "PASS" if item["top5_hit"] else "FAIL"
        print(
            f" {mark}  {item['id']}  hit={item['top5_hit']}  "
            f"p@5={item['precision_at_5']:.2f}  "
            f"{item['latency_ms']:.0f}ms  {item['top5']}"
        )
    ok = (
        summary["top5_accuracy"] >= 0.9
        and summary["precision_at_5"] >= 0.8
        and summary["sample_tracks_pass"]
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
