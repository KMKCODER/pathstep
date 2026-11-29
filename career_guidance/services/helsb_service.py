"""Rule-based HELSB loan eligibility checker (advisory only)."""

from .university_data import get_helsb_recognized_institutions, load_universities

# Simplified advisory thresholds inspired by common HELSB guidance.
# Not an official HELSB determination - students must verify with HELSB.
MIN_CREDITS = 5
MAX_ENGLISH_GRADE = 6  # ECZ: lower number is better; 6 = Credit


class HELSBEligibilityChecker:
    """Evaluate likely HELSB student-loan eligibility from self-reported inputs."""

    INCOME_BANDS = ("low", "medium", "high")

    def check(self, payload: dict) -> dict:
        """Return likely / possible / not_likely plus reasons, blockers, and warnings."""
        is_citizen = bool(payload.get("is_zambian_citizen"))
        has_admission = bool(payload.get("has_admission_offer"))
        institution = (payload.get("institution") or "").strip()
        credits = int(payload.get("credits_count") or 0)
        english = payload.get("english_grade")
        income = (payload.get("household_income_band") or "").strip().lower()
        already_funded = bool(payload.get("already_funded"))

        reasons: list[str] = []
        blockers: list[str] = []
        warnings: list[str] = []

        recognized = {name.lower() for name in get_helsb_recognized_institutions()}
        uni_lookup = {
            (u.get("short_name") or "").lower(): u for u in load_universities()
        }
        uni_lookup.update({u["name"].lower(): u for u in load_universities()})

        if not is_citizen:
            blockers.append("HELSB loans typically require Zambian citizenship.")
        else:
            reasons.append("Zambian citizenship requirement appears met.")

        if already_funded:
            blockers.append(
                "Existing comparable funding usually disqualifies a new HELSB loan."
            )
        else:
            reasons.append("No conflicting funding declared.")

        if english is None or english == "":
            blockers.append("English grade is required (Credit of 6 or better).")
        else:
            english = int(english)
            if english > MAX_ENGLISH_GRADE:
                blockers.append(
                    f"English grade {english} is weaker than a Credit (6 or better)."
                )
            else:
                reasons.append(f"English grade {english} meets the Credit threshold.")

        if credits < MIN_CREDITS:
            blockers.append(
                f"Need at least {MIN_CREDITS} O-Level Credits; you reported {credits}."
            )
        else:
            reasons.append(f"{credits} Credits meet the minimum academic bar.")

        if not has_admission:
            blockers.append(
                "An admission/offer letter from a recognized higher education institution is required."
            )
        else:
            reasons.append("Admission offer declared.")

        if not institution:
            blockers.append("Select the institution you plan to attend.")
        elif institution.lower() not in recognized and institution.lower() not in uni_lookup:
            warnings.append(
                f"{institution} is not in PathStep’s recognized list - confirm HELSB coverage directly."
            )
        else:
            uni = uni_lookup.get(institution.lower())
            label = uni["name"] if uni else institution
            reasons.append(f"Institution recognized in PathStep data: {label}.")
            if uni and uni.get("type") == "Private":
                warnings.append(
                    "Private universities may have different HELSB coverage - verify programme approval."
                )

        if income not in self.INCOME_BANDS:
            warnings.append("Household income band not provided; need is part of HELSB assessment.")
        elif income == "high":
            warnings.append(
                "Higher household income may reduce loan priority; HELSB still decides case-by-case."
            )
        elif income == "low":
            reasons.append("Lower household income band may support a stronger need case.")
        else:
            reasons.append("Medium household income band noted for need assessment.")

        if blockers:
            status = "not_likely"
            summary = "Based on your answers, HELSB loan approval looks unlikely right now."
        elif warnings:
            status = "possible"
            summary = "You may be eligible, but confirm borderline items with HELSB."
        else:
            status = "likely"
            summary = "You appear broadly eligible to apply for a HELSB student loan."

        return {
            "status": status,
            "summary": summary,
            "reasons": reasons,
            "blockers": blockers,
            "warnings": warnings,
            "disclaimer": (
                "Advisory only. PathStep does not replace official HELSB assessment. "
                "Verify requirements, deadlines, and application steps at helsb.gov.zm "
                "or your institution’s student finance office."
            ),
            "next_steps": [
                "Gather NRC, Grade 12 results, and admission letter.",
                "Confirm your programme is on the HELSB-supported list.",
                "Apply through the official HELSB portal when the window opens.",
            ],
        }
