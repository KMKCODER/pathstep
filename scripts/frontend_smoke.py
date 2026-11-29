#!/usr/bin/env python
"""
Live frontend smoke run against a running Django server.

Usage:
    # Terminal 1
    python manage.py runserver 0.0.0.0:5000

    # Terminal 2
    python scripts/frontend_smoke.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"


def get(path: str) -> tuple[int, str, str]:
    req = urllib.request.Request(BASE + path, method="GET")
    with urllib.request.urlopen(req, timeout=10) as res:
        body = res.read().decode("utf-8", errors="replace")
        return res.status, res.headers.get("Content-Type", ""), body


def post_json(path: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as res:
        return res.status, json.loads(res.read().decode("utf-8"))


def main() -> int:
    print(f"Frontend smoke test against {BASE}\n")
    checks: list[tuple[str, bool, str]] = []

    try:
        status, ctype, html = get("/")
        ok = status == 200 and "PathStep" in html and 'id="manual-form"' in html
        checks.append(("GET / (HTML shell)", ok, f"status={status}, type={ctype}"))
    except urllib.error.URLError as exc:
        print(f"FAILED: cannot reach server at {BASE}")
        print(f"  {exc}")
        print("\nStart the app first:")
        print("  python manage.py runserver 0.0.0.0:5000")
        return 1

    for path, marker in (
        ("/static/css/style.css", ".match-card"),
        ("/static/js/app.js", "/api/manual-entry"),
        ("/helsb", 'id="helsb-form"'),
    ):
        status, _, body = get(path)
        ok = status == 200 and marker in body
        checks.append((f"GET {path}", ok, f"status={status}"))

    status, _, body = get("/api/health")
    ok = status == 200 and '"ok"' in body
    checks.append(("GET /api/health", ok, f"status={status}"))

    status, match = post_json(
        "/api/manual-entry",
        {
            "grades": {
                "English": 1,
                "Mathematics": 2,
                "Biology": 1,
                "Chemistry": 1,
                "Physics": 2,
            }
        },
    )
    careers = [m.get("career", "") for m in match.get("matches", [])]
    ok = status == 200 and len(careers) > 0
    checks.append(
        (
            "POST /api/manual-entry (Medicine track)",
            ok,
            f"status={status}, matches={careers[:3]}",
        )
    )

    status, chat = post_json(
        "/api/chat",
        {
            "question": "What scholarships are available at UNZA?",
            "grades": {"English": 1, "Mathematics": 2, "Biology": 1},
            "matches": match.get("matches", []),
        },
    )
    ok = status == 200 and bool(chat.get("answer"))
    checks.append(
        (
            "POST /api/chat",
            ok,
            f"status={status}, answer_len={len(chat.get('answer', ''))}",
        )
    )

    print("Results:")
    failed = 0
    for name, ok, detail in checks:
        mark = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"  [{mark}] {name} - {detail}")

    print()
    if failed:
        print(f"{failed} check(s) failed.")
        return 1

    print("All frontend smoke checks passed.")
    print(f"Open the UI in a browser: {BASE}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
