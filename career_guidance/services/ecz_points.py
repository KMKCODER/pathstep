"""Compute advisory ECZ points from Grade 12 subject grades."""

from .subjects import normalize_grades as _normalize_grades

# Lower numeric grade is better (1 = Distinction … 9 = Fail).
# PathStep uses the common “best six subjects including English” approach
# for an advisory points total used by many Zambian admissions conversations.
SUBJECTS_COUNTED = 6


def _grade_band(grade: int) -> str:
    if grade <= 2:
        return "Distinction"
    if grade <= 4:
        return "Merit"
    if grade <= 6:
        return "Credit"
    if grade == 7:
        return "Satisfactory"
    if grade == 8:
        return "Unsatisfactory"
    return "Fail"


def _strength_for_points(points: int, counted: int) -> dict:
    """Map points total to a strength label (lower points = stronger)."""
    if counted == 0:
        return {
            "label": "Incomplete",
            "level": 0,
            "max_level": 5,
            "description": "Enter grades to calculate an ECZ points summary.",
            "percent": 0,
        }

    # Scale assumes up to 6 subjects: best ≈ 6–18, weaker ≈ 37+.
    bands = [
        (18, "Outstanding", 5, "Top-tier aggregate - highly competitive for selective programmes."),
        (24, "Excellent", 4, "Strong aggregate - competitive for many university programmes."),
        (30, "Very Strong", 3, "Solid aggregate - good standing for a wide range of courses."),
        (36, "Strong", 2, "Respectable aggregate - suitable for many diploma and degree routes."),
        (42, "Moderate", 1, "Fair aggregate - check programme cut-offs and consider retakes where needed."),
        (999, "Developing", 0, "Higher points mean weaker grades - review subjects and explore alternative pathways."),
    ]

    for max_points, label, level, description in bands:
        if points <= max_points:
            # Invert for UI fill: stronger (higher level) = fuller bar.
            percent = round((level / 5) * 100)
            return {
                "label": label,
                "level": level,
                "max_level": 5,
                "description": description,
                "percent": percent,
            }

    return {
        "label": "Developing",
        "level": 0,
        "max_level": 5,
        "description": "Higher points mean weaker grades - review subjects and explore alternative pathways.",
        "percent": 0,
    }


def calculate_ecz_points(grades: dict[str, int | str]) -> dict:
    """
    Calculate advisory ECZ points from student grades.

    Rules:
    - Prefer best six subjects including English when English is present.
    - Points = sum of selected subject grades (lower total is stronger).
    """
    normalized = _normalize_grades(grades)
    if not normalized:
        return {
            "points": None,
            "subjects_counted": 0,
            "subjects": [],
            "method": f"Best {SUBJECTS_COUNTED} subjects including English",
            "strength": _strength_for_points(0, 0),
            "disclaimer": (
                "Advisory PathStep calculation. Institutions may use different cut-off "
                "rules - always verify with ECZ and your target university."
            ),
        }

    english = None
    others: list[tuple[str, int]] = []
    for subject, grade in normalized.items():
        if subject.lower() == "english":
            english = ("English", grade)
        else:
            others.append((subject, grade))

    # Best = lowest grade numbers
    others.sort(key=lambda item: (item[1], item[0]))

    selected: list[tuple[str, int]] = []
    if english is not None:
        selected.append(english)
        remaining = SUBJECTS_COUNTED - 1
        selected.extend(others[:remaining])
    else:
        selected = others[:SUBJECTS_COUNTED]

    selected.sort(key=lambda item: (item[1], item[0]))
    points = sum(grade for _, grade in selected)

    subjects = [
        {
            "subject": subject,
            "grade": grade,
            "band": _grade_band(grade),
            "included": True,
        }
        for subject, grade in selected
    ]

    return {
        "points": points,
        "subjects_counted": len(selected),
        "subjects": subjects,
        "method": f"Best {SUBJECTS_COUNTED} subjects including English",
        "strength": _strength_for_points(points, len(selected)),
        "disclaimer": (
            "Advisory PathStep calculation based on best six ECZ subjects "
            "(including English when provided). Lower points are stronger. "
            "Verify cut-offs with institutions and ECZ."
        ),
    }
