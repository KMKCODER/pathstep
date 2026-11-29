"""Load Zambian university ranking data sourced from uniRank and EduRank."""

import json
from pathlib import Path

from django.conf import settings

DEFAULT_SOURCES = [
    {
        "id": "unirank",
        "name": "uniRank",
        "year": 2026,
        "url": "https://www.unirank.org/zm/ranking/",
        "note": "2026 Zambian University Ranking based on web metrics of accredited institutions.",
    },
    {
        "id": "edurank",
        "name": "EduRank",
        "year": 2026,
        "url": "https://edurank.org/geo/zm/",
        "note": "2026 Zambia ranking based on research outputs, non-academic prominence, and alumni influence.",
    },
]


def _load_raw() -> dict:
    """Read zambian_universities.json, or empty lists if the file is missing."""
    path = Path(settings.UNIVERSITIES_JSON_PATH)
    if not path.exists():
        return {"sources": DEFAULT_SOURCES, "universities": []}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return {"sources": DEFAULT_SOURCES, "universities": data}
    return {
        "sources": data.get("sources") or DEFAULT_SOURCES,
        "universities": data.get("universities", []),
    }


def get_ranking_sources() -> list[dict]:
    return _load_raw()["sources"]


def load_universities() -> list[dict]:
    universities = _load_raw()["universities"]
    return sorted(
        universities,
        key=lambda u: (
            u.get("unirank_rank") is None,
            u.get("unirank_rank") if u.get("unirank_rank") is not None else 999,
            u.get("name", ""),
        ),
    )


def get_helsb_recognized_institutions() -> list[str]:
    """Return short names of institutions commonly used in HELSB checks."""
    return [u.get("short_name") or u["name"] for u in load_universities()]


def resolve_institutions(names: list[str]) -> list[dict]:
    """Map career institution labels to display name + website when known."""
    unis = load_universities()
    by_key: dict[str, dict] = {}
    for uni in unis:
        for key in (uni.get("short_name"), uni.get("name")):
            if key:
                by_key[key.lower()] = uni
                # Also allow partial aliases without "University"
                short = key.lower().replace(" university", "").strip()
                by_key[short] = uni

    # Common career-JSON labels that don't exactly match short_name/name
    aliases = {
        "levy mwanawasa medical university": "lmmu",
        "mulungushi university": "mulungushi",
        "kwame nkrumah university": "knu",
        "copperbelt university": "cbu",
        "the copperbelt university": "cbu",
        "university of zambia": "unza",
        "university of lusaka": "unilus",
        "zcas university": "zcas",
    }

    resolved: list[dict] = []
    for raw in names:
        key = raw.strip().lower()
        key = aliases.get(key, key)
        uni = by_key.get(key)
        if uni:
            resolved.append(
                {
                    "name": uni.get("short_name") or uni["name"],
                    "full_name": uni["name"],
                    "website": uni.get("website") or "",
                    "logo_url": uni.get("logo_url") or "",
                }
            )
        else:
            resolved.append(
                {
                    "name": raw,
                    "full_name": raw,
                    "website": "",
                    "logo_url": "",
                }
            )
    return resolved


def rankings_disclaimer() -> str:
    return (
        "Ranks shown are published by uniRank (2026 Zambian University Ranking) and "
        "EduRank (2026 best universities in Zambia). PathStep displays both for comparison; "
        "methodologies differ and neither is an official Zambian government league table. "
        "Always verify programmes and admission requirements with each institution."
    )
