"""Classify an ECZ sitting and gate university matching."""

from __future__ import annotations

from .subjects import (
    ABSENT_GRADE,
    CREDIT_OR_BETTER_MAX,
    FAIL_GRADE,
    PASS_OR_BETTER_MAX,
    normalize_sitting,
)

STATUS_SCHOOL_CERTIFICATE = "school_certificate"
STATUS_GCE = "gce"
STATUS_FAIL = "fail"
STATUS_ABSENT = "absent"

ROUTE_FIVE_TWO = "five_subjects_two_credits"
ROUTE_SIX_ONE = "six_subjects_one_credit"

MATCHING_RULES: list[str] = [
    "School Certificate: pass 5 subjects at grade 8 or better, including English, with at least 2 credits (grade 6 or better).",
    "Or pass 6 subjects including English with at least 1 credit, all in one sitting.",
    "GCE: passed at least one subject but did not meet School Certificate rules.",
    "Fail: no subject passed (all grade 9).",
    "Absent: absent in every subject.",
    "Zambian universities generally consider a School Certificate sitting only.",
]


def _english_grade(sitting: dict[str, int]) -> int | None:
    for subject, grade in sitting.items():
        if subject.lower() == "english":
            return grade
    return None


def _is_pass(grade: int) -> bool:
    return ABSENT_GRADE < grade <= PASS_OR_BETTER_MAX


def _is_credit(grade: int) -> bool:
    return ABSENT_GRADE < grade <= CREDIT_OR_BETTER_MAX


def classify_ecz_results(grades: dict | None) -> dict:
    """
    Classify a sitting as School Certificate, GCE, Fail, or Absent.

    University programmes are treated as eligible only for a School Certificate.
    Grades entered here are assessed as one sitting.
    """
    sitting = normalize_sitting(grades)
    passed = {subject: grade for subject, grade in sitting.items() if _is_pass(grade)}
    credits = {subject: grade for subject, grade in sitting.items() if _is_credit(grade)}
    english_grade = _english_grade(sitting)
    english_passed = english_grade is not None and _is_pass(english_grade)
    all_absent = bool(sitting) and all(grade == ABSENT_GRADE for grade in sitting.values())

    path_a = len(passed) >= 5 and english_passed and len(credits) >= 2
    path_b = len(passed) >= 6 and english_passed and len(credits) >= 1
    university_eligible = path_a or path_b

    if all_absent:
        status = STATUS_ABSENT
        label = "Absent"
        route = None
        summary = (
            "You were recorded as absent in every subject. Universities cannot "
            "consider this sitting."
        )
    elif sitting and not passed:
        status = STATUS_FAIL
        label = "Fail"
        route = None
        summary = (
            "No subject was passed (grade 8 or better). This sitting is a Fail "
            "and universities will not consider it."
        )
    elif university_eligible:
        status = STATUS_SCHOOL_CERTIFICATE
        label = "School Certificate"
        route = ROUTE_FIVE_TWO if path_a else ROUTE_SIX_ONE
        if path_a:
            summary = (
                "School Certificate: 5 or more subjects passed including English, "
                "with at least 2 credits. Universities can consider this sitting; "
                "they still apply their own programme cut-offs."
            )
        else:
            summary = (
                "School Certificate: 6 or more subjects passed including English, "
                "with at least 1 credit, in one sitting. Universities can consider "
                "this sitting; they still apply their own programme cut-offs."
            )
    elif passed:
        status = STATUS_GCE
        label = "General Certificate of Education (GCE)"
        route = None
        summary = (
            "These results meet GCE (at least one subject passed) but not a full "
            "School Certificate. Zambian universities generally will not consider "
            "an application until you have a School Certificate."
        )
    else:
        status = STATUS_FAIL
        label = "Fail"
        route = None
        summary = "Enter your ECZ grades to classify this sitting."

    checks = _build_checks(
        passed=passed,
        credits=credits,
        english_grade=english_grade,
        english_passed=english_passed,
        status=status,
    )

    return {
        "status": status,
        "label": label,
        "university_eligible": university_eligible,
        "route": route,
        "summary": summary,
        "passed_count": len(passed),
        "credit_count": len(credits),
        "english_passed": english_passed,
        "english_grade": english_grade,
        "sitting_note": "Assessed as one sitting from the grades you entered.",
        "checks": checks,
    }


def _build_checks(
    *,
    passed: dict[str, int],
    credits: dict[str, int],
    english_grade: int | None,
    english_passed: bool,
    status: str,
) -> list[dict]:
    if english_grade is None:
        english_detail = "English was not entered. A School Certificate requires a pass in English."
    elif english_grade == ABSENT_GRADE:
        english_detail = "English is marked absent, so it does not count as a pass."
    elif english_grade == FAIL_GRADE:
        english_detail = "English is grade 9 (Fail). A School Certificate requires English at grade 8 or better."
    elif english_passed:
        english_detail = f"English grade {english_grade} is a pass."
    else:
        english_detail = f"English grade {english_grade} does not count as a pass."

    passed_detail = (
        f"{len(passed)} subject{'s' if len(passed) != 1 else ''} passed at grade 8 or better. "
        "School Certificate needs 5 passes with 2 credits, or 6 passes with 1 credit."
    )
    credit_detail = (
        f"{len(credits)} credit{'s' if len(credits) != 1 else ''} (grade 6 or better). "
        "Need 2 credits with 5 passes, or 1 credit with 6 passes."
    )

    university_ok = status == STATUS_SCHOOL_CERTIFICATE
    if university_ok:
        university_detail = "School Certificate sitting - universities can consider these results."
    elif status == STATUS_GCE:
        university_detail = (
            "GCE only. Add passes or credits (including English) to reach a School Certificate."
        )
    elif status == STATUS_ABSENT:
        university_detail = "Absent in all subjects - universities cannot consider this sitting."
    else:
        university_detail = "No subject passed - universities cannot consider this sitting."

    return [
        {
            "ok": english_passed,
            "label": "English passed",
            "detail": english_detail,
        },
        {
            "ok": len(passed) >= 5,
            "label": "Subjects passed",
            "detail": passed_detail,
        },
        {
            "ok": (len(passed) >= 6 and len(credits) >= 1)
            or (len(passed) >= 5 and len(credits) >= 2),
            "label": "Credits",
            "detail": credit_detail,
        },
        {
            "ok": university_ok,
            "label": "University consideration",
            "detail": university_detail,
        },
    ]


def validate_matching_grades(grades: dict) -> dict:
    """
    Gate career matching on a School Certificate sitting.

    GCE, Fail, and all-absent results are not treated as university-eligible.
    """
    sitting = normalize_sitting(grades)
    if not sitting:
        return {
            "ok": False,
            "error": "Enter your ECZ grades to get career matches.",
            "issues": ["No grades selected yet."],
            "checks": [],
            "rules": MATCHING_RULES,
            "certificate": None,
        }

    certificate = classify_ecz_results(sitting)
    if certificate["university_eligible"]:
        return {
            "ok": True,
            "error": "",
            "issues": [],
            "checks": certificate["checks"],
            "rules": MATCHING_RULES,
            "certificate": certificate,
        }

    issues = [check["detail"] for check in certificate["checks"] if not check["ok"]]
    return {
        "ok": False,
        "error": certificate["summary"],
        "issues": issues,
        "checks": certificate["checks"],
        "rules": MATCHING_RULES,
        "certificate": certificate,
    }
