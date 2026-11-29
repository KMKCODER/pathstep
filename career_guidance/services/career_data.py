"""Load and query the Zambian careers JSON database."""

import json
from pathlib import Path

from django.conf import settings

ZAMBIAN_SUBJECT_GROUPS = [
    {
        "name": "Core subjects",
        "subjects": ["English", "Mathematics"],
    },
    {
        "name": "Sciences",
        "subjects": [
            "Biology",
            "Chemistry",
            "Physics",
            "Science",
            "Agricultural Science",
            "Additional Mathematics",
        ],
    },
    {
        "name": "Humanities & social sciences",
        "subjects": [
            "Civic Education",
            "Geography",
            "History",
            "Religious Education",
            "Literature in English",
        ],
    },
    {
        "name": "Business studies",
        "subjects": ["Accounts", "Commerce", "Economics", "Business Studies"],
    },
    {
        "name": "Technology & practical subjects",
        "subjects": [
            "Computer Studies",
            "Design and Technology",
            "Art and Design",
            "Food and Nutrition",
            "Home Management",
            "Music",
            "Physical Education",
        ],
    },
    {
        "name": "Languages",
        "subjects": [
            "Bemba",
            "Chinyanja",
            "French",
            "Kaonde",
            "Lozi",
            "Lunda",
            "Luvale",
            "Tonga",
        ],
    },
]


def load_careers() -> list[dict]:
    path = Path(settings.CAREERS_JSON_PATH)
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else data.get("careers", [])


def get_supported_subjects() -> list[str]:
    subjects = {
        subject
        for group in ZAMBIAN_SUBJECT_GROUPS
        for subject in group["subjects"]
    }
    for career in load_careers():
        subjects.update(career.get("required_subjects", {}).keys())
        subjects.update(career.get("subjects_required", []))
    return sorted(subjects)


def get_subject_groups() -> list[dict]:
    """Return ECZ subjects grouped for manual grade entry."""
    return ZAMBIAN_SUBJECT_GROUPS


def get_manual_entry_subjects() -> list[str]:
    """Return a flat ordered list of ECZ subjects for the manual-entry table."""
    seen: set[str] = set()
    ordered: list[str] = []
    for group in ZAMBIAN_SUBJECT_GROUPS:
        for subject in group["subjects"]:
            if subject not in seen:
                seen.add(subject)
                ordered.append(subject)
    return ordered


# Each chip maps to one career type (career_field) or a named career.
# Loose JSON tags like "Problem solving" are not used for filtering.
INTEREST_CATALOG: list[dict] = [
    {
        "label": "Health",
        "fields": ["Health"],
        "careers": [],
        "aliases": ["health", "medicine", "medical", "nursing", "doctor", "clinical"],
    },
    {
        "label": "Engineering",
        "fields": ["Engineering"],
        "careers": [],
        "aliases": ["engineering", "engineer"],
    },
    {
        "label": "Science",
        "fields": ["Natural Sciences"],
        "careers": [],
        "aliases": ["science", "sciences", "geology"],
    },
    {
        "label": "Technology",
        "fields": ["Technology"],
        "careers": ["Software Engineer"],
        "aliases": [
            "technology",
            "tech",
            "software",
            "computing",
            "it",
            "cybersecurity",
            "cyber security",
            "data analyst",
        ],
    },
    {
        "label": "Business",
        "fields": ["Business"],
        "careers": [],
        "aliases": ["business", "finance", "accounting", "commerce"],
    },
    {
        "label": "Economics",
        "fields": [],
        "careers": ["Economist"],
        "aliases": ["economics", "economist"],
    },
    {
        "label": "Agriculture",
        "fields": ["Agriculture"],
        "careers": [],
        "aliases": ["agriculture", "farming", "veterinary"],
    },
    {
        "label": "Teaching",
        "fields": ["Education"],
        "careers": [],
        "aliases": ["teaching", "teacher", "education"],
    },
    {
        "label": "Law",
        "fields": ["Legal"],
        "careers": [],
        "aliases": ["law", "legal", "justice", "lawyer"],
    },
    {
        "label": "Arts and Design",
        "fields": ["Arts"],
        "careers": ["Architect"],
        "aliases": [
            "art",
            "arts",
            "arts and design",
            "design",
            "photography",
            "architecture",
            "architect",
        ],
    },
    {
        "label": "Media & Communications",
        "fields": ["Media"],
        "careers": [],
        "aliases": [
            "writing",
            "media",
            "journalism",
            "communications",
            "media & communications",
        ],
    },
    {
        "label": "Hospitality",
        "fields": ["Hospitality"],
        "careers": [],
        "aliases": [
            "hospitality",
            "tourism",
            "hotel",
            "travel",
        ],
    },
    {
        "label": "Aviation",
        "fields": ["Aviation"],
        "careers": [],
        "aliases": [
            "aviation",
            "pilot",
            "flying",
            "aircraft",
            "zasti",
            "air traffic",
        ],
    },
    {
        "label": "Trades",
        "fields": ["Trades"],
        "careers": [],
        "aliases": [
            "trades",
            "skills",
            "tevet",
            "trade",
            "vocational",
            "electrician",
            "plumbing",
        ],
    },
    {
        "label": "Helping people",
        "fields": ["Social Sciences"],
        "careers": [],
        "aliases": ["helping people", "social work", "community"],
    },
]


def get_supported_interests() -> list[str]:
    """Return the exclusive interest chips shown on the matching form."""
    return [entry["label"] for entry in INTEREST_CATALOG]


def resolve_interest_token(token: str) -> dict | None:
    """Map a chip or typed interest to exact fields and career names."""
    needle = str(token or "").strip().lower()
    if not needle:
        return None
    for entry in INTEREST_CATALOG:
        labels = {entry["label"].lower(), *(alias.lower() for alias in entry.get("aliases", []))}
        if needle in labels:
            return {
                "fields": [field.lower() for field in entry.get("fields", [])],
                "careers": [name.lower() for name in entry.get("careers", [])],
            }
    return None
