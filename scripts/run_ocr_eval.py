#!/usr/bin/env python
"""Score synthetic OCR transcripts: extraction accuracy, CER, latency."""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "career_guidance_project.settings")

import django  # noqa: E402

django.setup()

from career_guidance.services.ocr_metrics import run_evaluation  # noqa: E402


def main() -> int:
    summary = run_evaluation()
    out = ROOT / "data" / "evaluation" / "ocr_eval_results.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(
        "OCR eval "
        f"n={summary['n']}  "
        f"accuracy={summary['extraction_accuracy']:.3f}  "
        f"cer={summary['cer']:.3f}  "
        f"latency_mean={summary['latency_mean_ms']:.1f}ms"
    )
    if summary.get("notes"):
        print(summary["notes"])
    for item in summary["items"]:
        mark = "PASS" if item["accuracy"] >= 0.95 and item["cer"] <= 0.05 else "FAIL"
        print(
            f" {mark}  {item['id']}  acc={item['accuracy']:.2f}  "
            f"cer={item['cer']:.2f}  {item['latency_ms']:.1f}ms"
        )
    return 0 if summary["extraction_accuracy"] >= 0.95 else 1


if __name__ == "__main__":
    raise SystemExit(main())
