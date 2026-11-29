#!/usr/bin/env python
"""Score the 30-question RAG set: groundedness, citations, hit rate, latency."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "career_guidance_project.settings")

import django  # noqa: E402

django.setup()

from career_guidance.services.rag_metrics import run_evaluation  # noqa: E402


def main() -> int:
    summary = run_evaluation()
    out = ROOT / "data" / "evaluation" / "rag_eval_results.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(
        "RAG eval "
        f"n={summary['n']}  "
        f"groundedness={summary['groundedness']:.3f}  "
        f"citation_accuracy={summary['citation_accuracy']:.3f}  "
        f"retrieval_hit_rate={summary['retrieval_hit_rate']:.3f}  "
        f"latency_p50={summary['latency_p50_ms']:.1f}ms  "
        f"latency_p95={summary['latency_p95_ms']:.1f}ms"
    )
    for item in summary["items"]:
        mark = "PASS" if item["retrieval_hit"] else "FAIL"
        print(
            f" {mark}  {item['id']}  hit={item['retrieval_hit']}  "
            f"ground={item['groundedness']:.2f}  cite={item['citation_accuracy']:.2f}  "
            f"{item['latency_ms']:.0f}ms"
        )
    return 0 if summary["retrieval_hit_rate"] >= 0.9 else 1


if __name__ == "__main__":
    raise SystemExit(main())
