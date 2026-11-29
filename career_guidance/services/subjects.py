"""Canonical ECZ subject names and grade lookup helpers."""

from __future__ import annotations

# Common slip / form wording → names used in zambian_careers.json
SUBJECT_ALIASES = {
    "eng": "English",
    "english language": "English",
    "math": "Mathematics",
    "maths": "Mathematics",
    "mathematics": "Mathematics",
    "pure mathematics": "Mathematics",
    "additional maths": "Additional Mathematics",
    "additional mathematics": "Additional Mathematics",
    "add maths": "Additional Mathematics",
    "bio": "Biology",
    "biology": "Biology",
    "chem": "Chemistry",
    "chemistry": "Chemistry",
    "phy": "Physics",
    "physics": "Physics",
    "sci": "Science",
    "science": "Science",
    "combined science": "Science",
    "agric": "Agricultural Science",
    "agriculture": "Agricultural Science",
    "agricultural science": "Agricultural Science",
    "civic": "Civic Education",
    "civic education": "Civic Education",
    "civics": "Civic Education",
    "geo": "Geography",
    "geography": "Geography",
    "hist": "History",
    "history": "History",
    "re": "Religious Education",
    "religious education": "Religious Education",
    "bible knowledge": "Religious Education",
    "lit": "Literature in English",
    "literature": "Literature in English",
    "literature in english": "Literature in English",
    "accounts": "Accounts",
    "principles of accounts": "Accounts",
    "accounting": "Accounts",
    "commerce": "Commerce",
    "economics": "Economics",
    "business studies": "Business Studies",
    "computer studies": "Computer Studies",
    "ict": "Computer Studies",
    "information technology": "Computer Studies",
    "design and technology": "Design and Technology",
    "design & technology": "Design and Technology",
    "art": "Art and Design",
    "art and design": "Art and Design",
    "food and nutrition": "Food and Nutrition",
    "home management": "Home Management",
    "music": "Music",
    "physical education": "Physical Education",
    "pe": "Physical Education",
}


ABSENT_GRADE = 0
PASS_OR_BETTER_MAX = 8  # ECZ: grade 8 (Unsatisfactory) and better is a pass
CREDIT_OR_BETTER_MAX = 6  # ECZ: 1–6 = Distinction / Merit / Credit
FAIL_GRADE = 9

_ABSENT_LABELS = {"abs", "absent", "a"}


def canonical_subject_name(raw: str) -> str:
    """Map a subject label to the career-JSON name (aliases or title case)."""
    cleaned = " ".join(str(raw).strip().lower().split())
    if cleaned in SUBJECT_ALIASES:
        return SUBJECT_ALIASES[cleaned]
    return str(raw).strip().title()


def parse_ecz_grade(value) -> int | None:
    """Parse one ECZ mark: 0 = absent, 1–9 = grade. Invalid values return None."""
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip().lower()
        if text in _ABSENT_LABELS:
            return ABSENT_GRADE
        try:
            value = int(text)
        except ValueError:
            return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number == ABSENT_GRADE or 1 <= number <= FAIL_GRADE:
        return number
    return None


def _normalize(grades: dict | None, *, include_absent: bool) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for subject, grade in (grades or {}).items():
        value = parse_ecz_grade(grade)
        if value is None:
            continue
        if not include_absent and value == ABSENT_GRADE:
            continue
        name = canonical_subject_name(subject)
        if name not in normalized or value < normalized[name]:
            normalized[name] = value
    return normalized


def normalize_grades(grades: dict | None) -> dict[str, int]:
    """Canonical subject → ECZ grade (1–9). Absent marks are omitted."""
    return _normalize(grades, include_absent=False)


def normalize_sitting(grades: dict | None) -> dict[str, int]:
    """Canonical subject → mark including absent (0) and grades 1–9."""
    return _normalize(grades, include_absent=True)


def lookup_requirement_grade(
    grades: dict[str, int], required_subject: str
) -> tuple[int | None, str | None]:
    """
    Find the student's grade for a required subject.

    Exact subject first, then:
    - Additional Mathematics may stand in for Mathematics
    - Combined Science may stand in for Biology, Chemistry, or Physics
    """
    name = canonical_subject_name(required_subject)
    if name in grades:
        return grades[name], name
    if name == "Mathematics" and "Additional Mathematics" in grades:
        return grades["Additional Mathematics"], "Additional Mathematics"
    if name in {"Biology", "Chemistry", "Physics"} and "Science" in grades:
        return grades["Science"], "Science"
    return None, None
