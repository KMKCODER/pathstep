"""Rule-based career recommendation engine."""

import re

from .career_data import load_careers, resolve_interest_token
from .subjects import lookup_requirement_grade, normalize_grades
from .university_data import resolve_institutions

HARDNESS_WEIGHT = 0.06
QUALITY_WEIGHT = 0.04
SPECIFICITY_WEIGHT = 0.12
INTEREST_BONUS_PER_TAG = 0.05
INTEREST_BONUS_CAP = 0.20


def score_as_percent(score) -> int | None:
    """Convert a 0–1 fit score to a clamped 0–100 percentage."""
    try:
        value = float(score)
    except (TypeError, ValueError):
        return None
    return int(round(min(1.0, max(0.0, value)) * 100))


def match_strength(score: float, met: int, total: int) -> dict:
    """Derive a human strength label from match score and requirements met."""
    ratio = met / total if total else 0
    if score >= 0.95 and ratio >= 0.9:
        label, level = "Excellent", 5
    elif score >= 0.8 or ratio >= 0.8:
        label, level = "Strong", 4
    elif score >= 0.6 or ratio >= 0.6:
        label, level = "Good", 3
    elif score >= 0.4 or ratio >= 0.4:
        label, level = "Fair", 2
    else:
        label, level = "Weak", 1

    return {
        "label": label,
        "level": level,
        "max_level": 5,
        "percent": round((level / 5) * 100),
    }


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _whole_word_in(token: str, text: str) -> bool:
    """True when token appears as a whole word in text (not a loose substring)."""
    if not token or not text:
        return False
    return re.search(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])", text) is not None


def _interest_hits(token: str, haystack: list[str]) -> bool:
    """Exact or whole-word match against career tags, name, or field."""
    for item in haystack:
        if not item:
            continue
        if token == item or _whole_word_in(token, item):
            return True
    return False


def _interest_hit_count(
    selected: list[str],
    career_interests: list[str],
    career_name: str = "",
    career_field: str = "",
) -> int:
    if not selected:
        return 0
    haystack = [i.lower() for i in career_interests if i]
    if career_name:
        haystack.append(career_name.lower())
    if career_field:
        haystack.append(career_field.lower())
    hits = 0
    for raw in selected:
        token = str(raw).strip().lower()
        if token and _interest_hits(token, haystack):
            hits += 1
    return hits


def career_matches_interests(
    selected: list[str],
    career_interests: list[str],
    career_name: str = "",
    career_field: str = "",
) -> bool:
    """True when no interests are selected, or the career matches at least one type.

    Preset chips resolve through INTEREST_CATALOG (one type per chip).
    Unknown typed interests match a career name as a whole word, or an exact field.
    JSON interest tags are not used for inclusion - they only affect ranking.
    """
    tokens = [str(item).strip().lower() for item in (selected or []) if str(item).strip()]
    if not tokens:
        return True

    field = (career_field or "").strip().lower()
    name = (career_name or "").strip().lower()

    for token in tokens:
        resolved = resolve_interest_token(token)
        if resolved:
            if field and field in resolved["fields"]:
                return True
            if name and name in resolved["careers"]:
                return True
            continue
        if field and token == field:
            return True
        if _whole_word_in(token, name):
            return True
    return False


def _interest_bonus(
    selected: list[str],
    career_interests: list[str],
    career_name: str = "",
    career_field: str = "",
) -> float:
    """Small ranking boost per overlapping interest, capped so chips stay optional."""
    hits = _interest_hit_count(selected, career_interests, career_name, career_field)
    return min(INTEREST_BONUS_CAP, hits * INTEREST_BONUS_PER_TAG)


class CareerRecommendationEngine:
    """Score student grades against Zambian career requirements."""

    def recommend(
        self,
        grades: dict[str, int | str],
        interests: list[str] | None = None,
        top_n: int = 10,
    ) -> list[dict]:
        """
        Return ranked career matches.

        ECZ grades: 1 (best) through 9 (fail). Lower numeric grade is better.
        """
        normalized = normalize_grades(grades)
        interests = [str(i).strip().lower() for i in (interests or []) if str(i).strip()]
        results: list[dict] = []

        for career in load_careers():
            required = career.get("required_subjects", {})
            if not required:
                continue

            scored = self._score_career(career, required, normalized, interests)
            if scored is not None:
                results.append(scored)

        results.sort(
            key=lambda x: (x["score"], x["strength"]["level"], len(x["requirement_details"])),
            reverse=True,
        )
        return results[:top_n]

    def _score_career(
        self,
        career: dict,
        required: dict,
        grades: dict[str, int],
        interests: list[str],
    ) -> dict | None:
        """Score one career; return None if no required subject is met or interests exclude it."""
        met = 0
        total = len(required)
        details: list[dict] = []
        hardness_parts: list[float] = []
        quality_parts: list[float] = []

        for subject, max_grade in required.items():
            max_g = int(max_grade)
            student_grade, source = lookup_requirement_grade(grades, subject)
            is_met = student_grade is not None and student_grade <= max_g
            if is_met:
                met += 1
                quality_parts.append((9 - student_grade) / 8)  # 1 is best; scale 0–1
            hardness_parts.append((9 - max_g) / 8)  # Stricter required_max → harder career
            details.append(
                {
                    "subject": subject,
                    "required_max": max_g,
                    "student_grade": student_grade,
                    "met": is_met,
                    "source": source,
                }
            )

        if met == 0:
            return None

        coverage = met / total
        hardness = _mean(hardness_parts)
        quality = _mean(quality_parts)
        specificity = min(1.0, total / 5.0)
        career_interests = [i.lower() for i in career.get("interests", [])]
        career_name = career.get("career", "")
        career_field = career.get("career_field", "")
        if not career_matches_interests(interests, career_interests, career_name, career_field):
            return None
        bonus = _interest_bonus(interests, career_interests, career_name, career_field)
        # Coverage dominates; hardness/quality/specificity are small tie-breakers.
        # Interest is a capped bonus so chips cannot invent eligibility.
        score = round(
            coverage
            * (
                0.78
                + SPECIFICITY_WEIGHT * specificity
                + HARDNESS_WEIGHT * hardness
                + QUALITY_WEIGHT * quality
            )
            + bonus,
            3,
        )

        scholarships = career.get("scholarships", [])
        helsb_eligible = bool(
            career.get("helsb_eligible")
            or any("helsb" in str(s).lower() or "helb" in str(s).lower() for s in scholarships)
        )

        return {
            "career": career["career"],
            "career_field": career.get("career_field", ""),
            "description": career.get("description", ""),
            "score": score,
            "score_percent": score_as_percent(score),
            "strength": match_strength(score, met, total),
            "requirements_met": f"{met}/{total}",
            "requirement_details": details,
            "institutions": resolve_institutions(career.get("institutions", [])),
            "minimum_grade": career.get("minimum_grade", ""),
            "scholarships": scholarships,
            "helsb_eligible": helsb_eligible,
            "helsb_label": "Likely HELSB-supported" if helsb_eligible else "Confirm HELSB coverage",
            "salary_range_zmw": career.get("salary_range_zmw", "Varies"),
            "salary_note": career.get("salary_note", ""),
            "image_url": career.get("image_url", ""),
            "image_alt": career.get("image_alt", f"{career['career']} career pathway"),
        }
