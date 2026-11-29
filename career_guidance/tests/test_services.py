import pytest

from career_guidance.services.career_data import (
    get_supported_interests,
    load_careers,
)
from career_guidance.services.career_engine import (
    CareerRecommendationEngine,
    career_matches_interests,
    score_as_percent,
)
from career_guidance.services.ecz_points import calculate_ecz_points
from career_guidance.services.grade_rules import validate_matching_grades
from career_guidance.services.helsb_service import HELSBEligibilityChecker
from career_guidance.services.ocr_service import OCRService
from career_guidance.services.rag_corpus import load_documents, retrieve_chunks
from career_guidance.services.rag_guardrails import (
    ABOUT_ANSWER,
    COLLEGE_SCOPE_NOTE,
    HELSB_LOAN_SCOPE_NOTE,
    SCOPE_ANSWER,
    clip_answer,
    forbid_eligibility_claim,
    is_about_pathstep,
    is_college_question,
    is_greeting,
    is_helsb_loan_question,
    is_out_of_domain,
    sanitize_generated_answer,
    sitting_from_grades,
    strip_leading_greeting,
    student_facing_text,
)
from career_guidance.services.rag_ingest import extract_text, ingest_directory
from career_guidance.services.rag_service import RAGService
from career_guidance.services.university_data import load_universities


class TestOCRService:
    def test_parse_grades_from_text(self):
        ocr = OCRService()
        text = "English 2\nMathematics 3\nBiology 1\nChemistry 2\nPhysics 4"
        grades = ocr.parse_grades_from_text(text)
        assert grades["English"] == 2
        assert grades["Mathematics"] == 3
        assert grades["Biology"] == 1

    def test_parse_normalizes_aliases_and_punctuation(self):
        ocr = OCRService()
        text = "Eng: 2\nMaths - 3\nCivic Education 4\nComputer Studies 5"
        grades = ocr.parse_grades_from_text(text)
        assert grades["English"] == 2
        assert grades["Mathematics"] == 3
        assert grades["Civic Education"] == 4
        assert grades["Computer Studies"] == 5

    def test_parse_keeps_stronger_grade_on_duplicates(self):
        ocr = OCRService()
        text = "English 5\nEnglish 2"
        grades = ocr.parse_grades_from_text(text)
        assert grades["English"] == 2

    def test_parse_ignores_noise_lines(self):
        ocr = OCRService()
        text = "Candidate Name 1\nResults Statement 2\nEnglish 3\nGrade 4"
        grades = ocr.parse_grades_from_text(text)
        assert grades == {"English": 3}

    def test_parse_ecz_word_grades_from_digital_slip(self):
        ocr = OCRService()
        text = (
            "SUBJECT GRADE STANDARD\n"
            "4 MATHEMATICS                                                                                                 NINE         UNSATISFACTORY\n"
            "5 BIOLOGY                                                                                                     EIGHT         SATISFACTORY\n"
            "5 SCIENCE                                                                                                     EIGHT         SATISFACTORY\n"
            "One 75% - 100% Distinction\n"
        )
        grades = ocr.parse_grades_from_text(text)
        assert grades == {"Mathematics": 9, "Biology": 8, "Science": 8}

    def test_parse_ecz_word_grades_when_pdf_drops_newlines(self):
        ocr = OCRService()
        text = (
            "EXAMINATIONS COUNCIL OF ZAMBIA STATEMENT OF RESULTS "
            "4 MATHEMATICS NINE UNSATISFACTORY "
            "5 BIOLOGY EIGHT SATISFACTORY "
            "One 75% - 100% Distinction"
        )
        grades = ocr.parse_grades_from_text(text)
        assert grades["Mathematics"] == 9
        assert grades["Biology"] == 8

    def test_extract_from_sample_pdf_fixture(self):
        from pathlib import Path

        pytest.importorskip("pypdf")
        fixture = Path(__file__).parent / "fixtures" / "sample_results_slip.pdf"
        if not fixture.exists():
            pytest.skip("sample_results_slip.pdf fixture missing")
        ocr = OCRService()
        grades = ocr.extract_from_file(fixture)
        assert grades["Mathematics"] == 9
        assert grades["Biology"] == 8
        assert grades["Science"] == 8

    @pytest.mark.parametrize(
        ("filename", "expected"),
        [
            (
                "sample1.pdf",
                {
                    "English": 1,
                    "Civic Education": 4,
                    "Geography": 3,
                    "Bemba": 3,
                    "Mathematics": 3,
                    "Biology": 3,
                    "Science": 3,
                    "Art and Design": 3,
                },
            ),
            (
                "sample2.pdf",
                {
                    "English": 9,
                    "Civic Education": 9,
                    "Bemba": 8,
                    "Mathematics": 9,
                    "Biology": 9,
                    "Science": 9,
                    "Commerce": 9,
                    "Accounts": 9,
                },
            ),
            (
                "sample3.pdf",
                {
                    "English": 2,
                    "Civic Education": 1,
                    "Geography": 4,
                    "Bemba": 1,
                    "Mathematics": 1,
                    "Biology": 1,
                    "Science": 1,
                    "Art and Design": 2,
                },
            ),
        ],
    )
    def test_extract_from_sample_ecz_results(self, filename, expected):
        from pathlib import Path

        pytest.importorskip("pypdf")
        fixture = (
            Path(__file__).resolve().parents[2]
            / "docs"
            / "sample_ecz_results"
            / filename
        )
        if not fixture.exists():
            pytest.skip(f"{filename} missing from docs/sample_ecz_results")
        ocr = OCRService()
        assert ocr.extract_from_file(fixture) == expected

    def test_validate_file_rejects_bad_extension(self):
        ocr = OCRService()
        assert ocr.validate_file("virus.exe", 1000) is not None

    def test_validate_file_accepts_png(self):
        ocr = OCRService()
        assert ocr.validate_file("slip.png", 1000) is None

    def test_validate_file_accepts_pdf(self):
        ocr = OCRService()
        assert ocr.validate_file("slip.pdf", 1000) is None

    def test_validate_file_rejects_oversized(self):
        from django.conf import settings

        ocr = OCRService()
        too_big = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1
        error = ocr.validate_file("slip.pdf", too_big)
        assert error is not None
        assert str(settings.MAX_UPLOAD_SIZE_MB) in error

    def test_module_does_not_use_opencv(self):
        from pathlib import Path

        import career_guidance.services.ocr_service as ocr_module

        source = Path(ocr_module.__file__).read_text(encoding="utf-8")
        assert "cv2" not in source
        assert "opencv" not in source.lower()

    def test_preprocess_image_uses_pillow(self, tmp_path):
        from PIL import Image

        path = tmp_path / "slip.png"
        Image.new("RGB", (80, 40), "white").save(path)
        processed = OCRService()._preprocess_image(path)
        assert processed.mode == "L"
        assert max(processed.size) >= 1400

    def test_extract_from_image_parses_tesseract_text(self, tmp_path, monkeypatch):
        import sys
        from types import SimpleNamespace

        from PIL import Image

        path = tmp_path / "slip.png"
        Image.new("RGB", (200, 80), "white").save(path)
        fake = SimpleNamespace(
            image_to_string=lambda *_args, **_kwargs: "English 2\nMathematics 3"
        )
        monkeypatch.setitem(sys.modules, "pytesseract", fake)
        grades = OCRService().extract_from_image(path)
        assert grades == {"English": 2, "Mathematics": 3}

    def test_extract_from_generated_pdf(self, tmp_path):
        pytest.importorskip("pypdf")
        from reportlab.pdfgen import canvas

        pdf_path = tmp_path / "slip.pdf"
        drawing = canvas.Canvas(str(pdf_path))
        drawing.drawString(40, 750, "4 MATHEMATICS          NINE         UNSATISFACTORY")
        drawing.drawString(40, 730, "5 BIOLOGY              EIGHT        SATISFACTORY")
        drawing.save()

        grades = OCRService().extract_from_file(pdf_path)
        assert grades["Mathematics"] == 9
        assert grades["Biology"] == 8

    def test_extract_from_pdf_falls_back_to_embedded_images(self, tmp_path, monkeypatch):
        pytest.importorskip("pypdf")
        from PIL import Image
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas

        img_path = tmp_path / "slip.png"
        Image.new("RGB", (400, 200), "white").save(img_path)
        pdf_path = tmp_path / "scanned.pdf"
        drawing = canvas.Canvas(str(pdf_path))
        drawing.drawImage(ImageReader(str(img_path)), 40, 500, width=400, height=200)
        drawing.save()

        monkeypatch.setattr(
            OCRService,
            "extract_from_image",
            lambda self, path: {"English": 2, "Mathematics": 3},
        )
        grades = OCRService().extract_from_file(pdf_path)
        assert grades == {"English": 2, "Mathematics": 3}


class TestGradeRules:
    def test_school_certificate_five_passes_two_credits(self):
        result = validate_matching_grades(
            {
                "English": 4,
                "Mathematics": 6,
                "Biology": 8,
                "Chemistry": 8,
                "Geography": 8,
            }
        )
        assert result["ok"] is True
        cert = result["certificate"]
        assert cert["status"] == "school_certificate"
        assert cert["university_eligible"] is True
        assert cert["route"] == "five_subjects_two_credits"
        assert cert["passed_count"] == 5
        assert cert["credit_count"] == 2

    def test_school_certificate_six_passes_one_credit(self):
        result = validate_matching_grades(
            {
                "English": 7,
                "Mathematics": 8,
                "Biology": 8,
                "Chemistry": 8,
                "Geography": 8,
                "History": 6,
            }
        )
        assert result["ok"] is True
        cert = result["certificate"]
        assert cert["university_eligible"] is True
        assert cert["route"] == "six_subjects_one_credit"
        assert cert["passed_count"] == 6
        assert cert["credit_count"] == 1

    def test_gce_when_english_missing(self):
        result = validate_matching_grades(
            {
                "Mathematics": 2,
                "Biology": 1,
                "Chemistry": 1,
                "Physics": 2,
                "Geography": 3,
                "History": 4,
            }
        )
        assert result["ok"] is False
        assert result["certificate"]["status"] == "gce"
        assert result["certificate"]["university_eligible"] is False
        assert "School Certificate" in result["error"]

    def test_gce_when_five_passes_only_one_credit(self):
        result = validate_matching_grades(
            {
                "English": 4,
                "Mathematics": 8,
                "Biology": 8,
                "Chemistry": 8,
                "Geography": 8,
            }
        )
        assert result["ok"] is False
        assert result["certificate"]["status"] == "gce"
        assert result["certificate"]["passed_count"] == 5
        assert result["certificate"]["credit_count"] == 1

    def test_gce_when_too_few_passes(self):
        result = validate_matching_grades(
            {
                "English": 2,
                "Mathematics": 2,
            }
        )
        assert result["ok"] is False
        assert result["certificate"]["status"] == "gce"

    def test_fail_when_all_grade_nines(self):
        result = validate_matching_grades(
            {
                "English": 9,
                "Mathematics": 9,
                "Biology": 9,
            }
        )
        assert result["ok"] is False
        assert result["certificate"]["status"] == "fail"
        assert result["certificate"]["university_eligible"] is False

    def test_absent_when_all_subjects_absent(self):
        result = validate_matching_grades(
            {
                "English": 0,
                "Mathematics": "ABS",
            }
        )
        assert result["ok"] is False
        assert result["certificate"]["status"] == "absent"

    def test_rejects_empty_grades(self):
        result = validate_matching_grades({})
        assert result["ok"] is False
        assert "Enter your ECZ grades" in result["error"]


class TestScoreAsPercent:
    def test_converts_unit_interval_to_whole_percent(self):
        assert score_as_percent(0.95) == 95
        assert score_as_percent(0) == 0
        assert score_as_percent(1) == 100
        assert score_as_percent("0.804") == 80

    def test_clamps_and_rejects_invalid(self):
        assert score_as_percent(1.2) == 100
        assert score_as_percent(-0.3) == 0
        assert score_as_percent(None) is None
        assert score_as_percent("not-a-score") is None


class TestCareerRecommendationEngine:
    @pytest.fixture
    def engine(self):
        return CareerRecommendationEngine()

    def test_medicine_track(self, engine):
        grades = {
            "English": 1,
            "Mathematics": 2,
            "Biology": 1,
            "Chemistry": 1,
            "Physics": 2,
        }
        matches = engine.recommend(grades)
        careers = [m["career"] for m in matches]
        assert "Medical Doctor" in careers or "Clinical Officer" in careers
        top = matches[0]
        assert top["strength"]["label"] in {"Excellent", "Strong", "Good", "Fair", "Weak"}
        assert "score_percent" in top
        assert isinstance(top["score_percent"], int)
        assert 0 <= top["score_percent"] <= 100
        assert top["score_percent"] == int(round(min(1.0, max(0.0, top["score"])) * 100))
        assert "salary_range_zmw" in top
        assert isinstance(top["helsb_eligible"], bool)
        assert top["institutions"][0]["website"]

    def test_engineering_track(self, engine):
        grades = {
            "English": 3,
            "Mathematics": 2,
            "Physics": 2,
            "Chemistry": 3,
        }
        matches = engine.recommend(grades)
        careers = [m["career"] for m in matches]
        assert any(
            c in careers
            for c in ["Software Engineer", "Civil Engineer", "Electrical Engineer"]
        )

    def test_business_track(self, engine):
        grades = {
            "English": 4,
            "Mathematics": 5,
            "Accounts": 3,
            "Commerce": 4,
            "Economics": 4,
        }
        matches = engine.recommend(grades)
        careers = [m["career"] for m in matches]
        assert any(c in careers for c in ["Accountant", "Business Manager", "Economist"])

    def test_empty_grades_returns_empty(self, engine):
        assert engine.recommend({}) == []

    def test_subject_aliases_match_canonical_names(self, engine):
        matches = engine.recommend(
            {
                "Eng": 1,
                "Maths": 2,
                "Bio": 1,
                "Chem": 1,
                "Phy": 2,
            }
        )
        careers = [m["career"] for m in matches]
        assert "Medical Doctor" in careers or "Clinical Officer" in careers

    def test_combined_science_substitutes_for_separate_sciences(self, engine):
        matches = engine.recommend(
            {
                "English": 3,
                "Mathematics": 3,
                "Science": 2,
            }
        )
        details_by_career = {m["career"]: m["requirement_details"] for m in matches}
        pharmacist = details_by_career.get("Pharmacist") or details_by_career.get(
            "Biomedical Scientist"
        )
        assert pharmacist, "science-stream student should match a health career"
        science_backed = [
            d for d in pharmacist if d["source"] == "Science" and d["met"]
        ]
        assert science_backed

    def test_additional_maths_substitutes_for_mathematics(self, engine):
        matches = engine.recommend(
            {
                "English": 3,
                "Additional Mathematics": 2,
                "Physics": 3,
                "Chemistry": 4,
            }
        )
        software = next((m for m in matches if m["career"] == "Software Engineer"), None)
        assert software is not None
        maths = next(d for d in software["requirement_details"] if d["subject"] == "Mathematics")
        assert maths["met"] is True
        assert maths["source"] == "Additional Mathematics"

    def test_interest_bonus_raises_matching_career_score(self, engine):
        grades = {
            "English": 3,
            "Mathematics": 2,
            "Physics": 2,
            "Chemistry": 3,
            "Biology": 4,
        }
        base = {m["career"]: m["score"] for m in engine.recommend(grades, top_n=30)}
        boosted = engine.recommend(grades, interests=["Technology"], top_n=30)
        raised = [
            m
            for m in boosted
            if m["career"] in base and m["score"] > base[m["career"]]
        ]
        assert raised

    def test_interest_filters_to_related_careers(self, engine):
        grades = {
            "English": 3,
            "Mathematics": 2,
            "Physics": 2,
            "Chemistry": 3,
            "Biology": 4,
            "Geography": 3,
        }
        matches = engine.recommend(grades, interests=["Engineering"], top_n=30)
        assert matches
        careers = {m["career"] for m in matches}
        assert careers <= {
            career["career"]
            for career in load_careers()
            if (career.get("career_field") or "").lower() == "engineering"
        }
        assert "Medical Doctor" not in careers
        assert "Geologist" not in careers
        assert any("Engineer" in name for name in careers)
        assert {m["career_field"] for m in matches} == {"Engineering"}

    def test_interest_chips_are_exclusive_career_types(self, engine):
        grades = {
            "English": 1,
            "Mathematics": 2,
            "Biology": 1,
            "Chemistry": 1,
            "Physics": 2,
            "Geography": 3,
        }
        health = engine.recommend(grades, interests=["Health"], top_n=30)
        science = engine.recommend(grades, interests=["Science"], top_n=30)
        tech = engine.recommend(grades, interests=["Technology"], top_n=30)

        assert health
        assert {m["career_field"] for m in health} == {"Health"}
        assert "Software Engineer" not in {m["career"] for m in health}

        assert science
        assert "Medical Doctor" not in {m["career"] for m in science}
        assert all(m["career_field"] == "Natural Sciences" for m in science)

        assert {
            "Software Engineer",
            "Cyber Security Specialist",
            "Information Technology Specialist",
            "Network Engineer",
            "IT Support Specialist",
            "Data Analyst",
        } == {m["career"] for m in tech}
        assert set(get_supported_interests()) == {
            "Health",
            "Engineering",
            "Science",
            "Technology",
            "Business",
            "Economics",
            "Agriculture",
            "Teaching",
            "Law",
            "Arts and Design",
            "Media & Communications",
            "Hospitality",
            "Aviation",
            "Trades",
            "Helping people",
        }

        economics = engine.recommend(grades, interests=["Economics"], top_n=30)
        assert {m["career"] for m in economics} == {"Economist"}

        arts = engine.recommend(grades, interests=["Arts and Design"], top_n=30)
        assert arts
        assert {m["career_field"] for m in arts} <= {"Arts", "Engineering"}
        assert "Architect" in {m["career"] for m in arts}
        architecture_alias = engine.recommend(grades, interests=["architecture"], top_n=30)
        assert {m["career"] for m in architecture_alias} == {m["career"] for m in arts}

        media = engine.recommend(grades, interests=["Media & Communications"], top_n=30)
        writing_alias = engine.recommend(grades, interests=["writing"], top_n=30)
        assert {m["career_field"] for m in media} == {"Media"}
        assert {m["career"] for m in writing_alias} == {m["career"] for m in media}

        hospitality = engine.recommend(grades, interests=["Hospitality"], top_n=30)
        assert hospitality
        assert {m["career_field"] for m in hospitality} == {"Hospitality"}
        assert "Cabin Crew" in {m["career"] for m in hospitality}

        trades = engine.recommend(grades, interests=["Trades"], top_n=30)
        assert {
            "Electrician",
            "Plumber",
            "Automotive Mechanic",
            "Welder",
        } == {m["career"] for m in trades}

        aviation = engine.recommend(grades, interests=["Aviation"], top_n=30)
        assert aviation
        assert {m["career_field"] for m in aviation} == {"Aviation"}
        assert {"Pilot", "Aircraft Maintenance Engineer", "Air Traffic Controller"} <= {
            m["career"] for m in aviation
        }
        assert "Cabin Crew" not in {m["career"] for m in aviation}

    def test_typed_interest_boosts_matching_career_name(self, engine):
        grades = {
            "English": 3,
            "Mathematics": 2,
            "Physics": 2,
            "Chemistry": 3,
            "Biology": 4,
            "Geography": 3,
        }
        base = {m["career"]: m["score"] for m in engine.recommend(grades, top_n=30)}
        boosted = engine.recommend(grades, interests=["mining"], top_n=30)
        mining = next((m for m in boosted if m["career"] == "Mining Engineer"), None)
        assert mining is not None
        assert mining["score"] > base["Mining Engineer"]
        assert all(
            career_matches_interests(["mining"], [], m["career"], m.get("career_field", ""))
            for m in boosted
        )

    def test_requirement_details_explain_met_and_missed(self, engine):
        matches = engine.recommend(
            {
                "English": 3,
                "Mathematics": 5,
                "Accounts": 3,
                "Commerce": 4,
            }
        )
        assert matches
        top = matches[0]
        assert top["requirement_details"]
        assert all("subject" in d and "met" in d for d in top["requirement_details"])
        assert top["requirements_met"].count("/") == 1

    def test_stronger_grades_rank_competitive_careers_ahead_of_easy_fits(self, engine):
        matches = engine.recommend(
            {
                "English": 1,
                "Mathematics": 2,
                "Biology": 1,
                "Chemistry": 1,
                "Physics": 2,
            }
        )
        careers = [m["career"] for m in matches]
        health = {"Medical Doctor", "Clinical Officer", "Dentist", "Pharmacist"}
        top_three = set(careers[:3])
        assert top_three & health, f"health careers should lead a medicine profile, got {careers[:3]}"
        doctor_idx = next(
            (i for i, name in enumerate(careers) if name in {"Medical Doctor", "Dentist"}),
            None,
        )
        teacher_idx = next(
            (i for i, name in enumerate(careers) if "Teacher" in name),
            None,
        )
        assert doctor_idx is not None
        if teacher_idx is not None:
            assert doctor_idx < teacher_idx


class TestUniversityRankings:
    def test_load_universities_sorted(self):
        unis = load_universities()
        assert len(unis) >= 5
        assert unis[0]["short_name"] == "UNZA"
        assert unis[0]["unirank_rank"] == 1
        assert unis[0]["edurank_rank"] == 1

    def test_ranking_sources_cited(self):
        from career_guidance.services.university_data import get_ranking_sources

        sources = get_ranking_sources()
        urls = {s["url"] for s in sources}
        assert "https://www.unirank.org/zm/ranking/" in urls
        assert "https://edurank.org/geo/zm/" in urls


class TestHELSBEligibilityChecker:
    @pytest.fixture
    def checker(self):
        return HELSBEligibilityChecker()

    def test_likely_profile(self, checker):
        result = checker.check(
            {
                "is_zambian_citizen": True,
                "has_admission_offer": True,
                "institution": "UNZA",
                "credits_count": 6,
                "english_grade": 3,
                "household_income_band": "low",
                "already_funded": False,
            }
        )
        assert result["status"] == "likely"
        assert not result["blockers"]

    def test_blocks_weak_english(self, checker):
        result = checker.check(
            {
                "is_zambian_citizen": True,
                "has_admission_offer": True,
                "institution": "CBU",
                "credits_count": 5,
                "english_grade": 8,
                "household_income_band": "medium",
                "already_funded": False,
            }
        )
        assert result["status"] == "not_likely"
        assert any("English" in b for b in result["blockers"])

    def test_blocks_non_citizen_and_existing_funding(self, checker):
        result = checker.check(
            {
                "is_zambian_citizen": False,
                "has_admission_offer": True,
                "institution": "UNZA",
                "credits_count": 6,
                "english_grade": 3,
                "household_income_band": "low",
                "already_funded": True,
            }
        )
        assert result["status"] == "not_likely"
        assert any("citizenship" in b.lower() for b in result["blockers"])
        assert any("funding" in b.lower() for b in result["blockers"])

    def test_blocks_missing_english_credits_admission_and_institution(self, checker):
        result = checker.check(
            {
                "is_zambian_citizen": True,
                "has_admission_offer": False,
                "institution": "",
                "credits_count": 2,
                "english_grade": "",
                "household_income_band": "",
                "already_funded": False,
            }
        )
        assert result["status"] == "not_likely"
        joined = " ".join(result["blockers"]).lower()
        assert "english" in joined
        assert "credits" in joined
        assert "admission" in joined
        assert "institution" in joined
        assert any("income" in w.lower() for w in result["warnings"])

    def test_possible_when_private_or_unlisted_institution(self, checker):
        private = checker.check(
            {
                "is_zambian_citizen": True,
                "has_admission_offer": True,
                "institution": "Cavendish",
                "credits_count": 6,
                "english_grade": 3,
                "household_income_band": "high",
                "already_funded": False,
            }
        )
        assert private["status"] == "possible"
        assert private["warnings"]

        unlisted = checker.check(
            {
                "is_zambian_citizen": True,
                "has_admission_offer": True,
                "institution": "Unknown College of Skills",
                "credits_count": 6,
                "english_grade": 4,
                "household_income_band": "medium",
                "already_funded": False,
            }
        )
        assert unlisted["status"] == "possible"
        assert any("recognized" in w.lower() for w in unlisted["warnings"])


class TestECZPoints:
    def test_best_six_includes_english(self):
        summary = calculate_ecz_points(
            {
                "English": 3,
                "Mathematics": 2,
                "Biology": 4,
                "Chemistry": 5,
                "Physics": 6,
                "Geography": 1,
                "History": 8,
                "Civic Education": 7,
            }
        )
        assert summary["subjects_counted"] == 6
        # English(3) + Geography(1), Maths(2), Biology(4), Chemistry(5), Physics(6) = 21
        assert summary["points"] == 21
        names = [s["subject"] for s in summary["subjects"]]
        assert "English" in names
        assert "History" not in names
        assert summary["strength"]["label"] == "Excellent"

    def test_strength_outstanding_for_low_points(self):
        summary = calculate_ecz_points(
            {
                "English": 1,
                "Mathematics": 1,
                "Biology": 2,
                "Chemistry": 2,
                "Physics": 1,
                "Geography": 2,
            }
        )
        assert summary["points"] == 9
        assert summary["strength"]["label"] == "Outstanding"
        assert summary["strength"]["percent"] == 100

    def test_empty_grades_and_fail_bands(self):
        empty = calculate_ecz_points({})
        assert empty["points"] is None
        assert empty["subjects_counted"] == 0
        assert empty["strength"]["label"] == "Incomplete"
        weak = calculate_ecz_points(
            {
                "English": 8,
                "Mathematics": 9,
                "Biology": 8,
                "Chemistry": 8,
                "Physics": 8,
                "Geography": 9,
            }
        )
        assert weak["strength"]["label"] == "Developing"


class TestMatchReportService:
    def test_build_pdf_is_valid_pdf_bytes(self):
        from career_guidance.services.report_service import build_match_report_pdf

        pdf_bytes = build_match_report_pdf(
            matches=[
                {
                    "career": "Medicine (MBChB)",
                    "career_field": "Health",
                    "score": 0.95,
                    "strength": {"label": "Excellent"},
                    "requirements_met": "5/5",
                    "description": "Train as a medical doctor.",
                    "salary_range_zmw": "ZMW 15,000 – 45,000",
                    "helsb_label": "Likely HELSB-supported",
                    "institutions": [
                        {
                            "name": "University of Zambia",
                            "website": "https://www.unza.zm",
                        }
                    ],
                    "minimum_grade": "Strong science grades required.",
                    "image_url": "https://example.com/should-not-appear.png",
                }
            ],
            ecz_summary={
                "points": 12,
                "subjects_counted": 6,
                "method": "Best 6 subjects including English",
                "strength": {
                    "label": "Outstanding",
                    "description": "Top-tier aggregate.",
                },
                "subjects": [
                    {"subject": "English", "grade": 1, "band": "Distinction"},
                    {"subject": "Biology", "grade": 1, "band": "Distinction"},
                ],
            },
            grades={"English": 1, "Biology": 1},
            interests=["Medicine"],
        )

        from career_guidance.services.report_service import _fit_score_label

        assert _fit_score_label({"score": 0.95}) == "95%"
        assert _fit_score_label({"score": 0.804, "score_percent": 80}) == "80%"
        assert _fit_score_label({}) == "-"

        assert pdf_bytes[:4] == b"%PDF"
        assert len(pdf_bytes) > 500
        # Text-only: career card image URLs must not be embedded
        assert b"should-not-appear.png" not in pdf_bytes
        # Site theme (navy #1e3a8a, blue #3b82f6, coral #f97316) - not the old greens
        assert b"#006d2c" not in pdf_bytes
        assert b"#00441b" not in pdf_bytes


class TestRAGService:
    def test_corpus_is_seeded(self):
        chunks = load_documents()
        assert len(chunks) >= 6
        titles = {chunk.title.lower() for chunk in chunks}
        assert any("helsb" in title for title in titles)
        assert any("unza" in title or "university of zambia" in title for title in titles)
        assert any(chunk.doc_id == "what-it-takes-to-study" for chunk in chunks)
        assert any(chunk.doc_id == "about-zambian-universities" for chunk in chunks)
        assert any(chunk.doc_id == "teveta-colleges-and-skills" for chunk in chunks)
        assert any(chunk.doc_id == "aviation-training-zambia" for chunk in chunks)
        assert any(chunk.doc_id == "journalism-training-zambia" for chunk in chunks)
        assert any(chunk.doc_id == "architecture-training-zambia" for chunk in chunks)
        assert any(chunk.doc_id == "more-zambian-universities" for chunk in chunks)
        assert any(chunk.doc_id == "campuses-fees-intakes-deadlines" for chunk in chunks)
        assert any(chunk.doc_id == "zambian_careers" for chunk in chunks)

    def test_file_level_source_is_inherited_by_subsections(self, tmp_path):
        (tmp_path / "note.md").write_text(
            "# Note\n\nSource: https://example.org/helsb\n\nIntro text.\n\n"
            "## Details\n\nMore text.\n",
            encoding="utf-8",
        )
        by_title = {chunk.title: chunk for chunk in load_documents(tmp_path)}
        assert by_title["Note"].source == "https://example.org/helsb"
        assert by_title["Details"].source == "https://example.org/helsb"

    def test_section_source_overrides_file_default(self, tmp_path):
        (tmp_path / "unis.md").write_text(
            "# Guide\n\nSource: https://example.org/default\n\nOverview of two universities.\n\n"
            "## Alpha University\n\nSource: [Alpha advert](https://alpha.example/a.pdf)\n\nFive credits.\n\n"
            "## Beta University\n\nSources: [Beta page](https://beta.example/apply), [other](https://beta.example/x)\n\nCredits.\n",
            encoding="utf-8",
        )
        by_title = {chunk.title: chunk for chunk in load_documents(tmp_path)}
        assert by_title["Guide"].source == "https://example.org/default"
        assert by_title["Alpha University"].source == "https://alpha.example/a.pdf"
        assert by_title["Beta University"].source == "https://beta.example/apply"

    def test_eligibility_corpus_uses_per_section_sources(self):
        by_title = {
            chunk.title: chunk
            for chunk in load_documents()
            if chunk.doc_id == "zambian_undergraduate_eligibility_corpus"
        }
        unza = by_title["University of Zambia (UNZA)"]
        cbu = by_title["Copperbelt University (CBU)"]
        lmmu = by_title["Levy Mwanawasa Medical University (LMMU)"]
        assert "unza.zm" in unza.source
        assert "cbu.ac.zm" in cbu.source
        assert "lmmu.ac.zm" in lmmu.source
        assert unza.source != cbu.source
        assert "unza.zm" not in cbu.source
        assert by_title["Conventions"].source == ""

    def test_about_corpus_uses_per_section_sources(self):
        by_title = {
            chunk.title: chunk
            for chunk in load_documents()
            if chunk.doc_id == "about-zambian-universities"
        }
        unza = by_title["About the University of Zambia (UNZA)"]
        cbu = by_title["About the Copperbelt University (CBU)"]
        lmmu = by_title["About Levy Mwanawasa Medical University (LMMU)"]
        assert "unza" in unza.source
        assert "cbu.ac.zm" in cbu.source
        assert "lmmu.ac.zm" in lmmu.source
        assert unza.source != cbu.source
        assert "Great East Road" in unza.text
        assert "Kitwe" in cbu.text
        assert "Chainama" in lmmu.text
        assert unza.content_type == "institution"
        assert unza.institution == "unza"
        assert unza.last_verified == "2026-09-11"
        assert unza.source_authority == "institution"
        assert unza.review_due
        assert unza.status == "active"

    def test_eligibility_chunks_carry_programme_metadata(self):
        unza = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "zambian_undergraduate_eligibility_corpus"
            and chunk.title == "University of Zambia (UNZA)"
        )
        assert unza.content_type == "programme"
        assert unza.institution == "unza"
        assert unza.last_verified == "2026-09-11"
        assert unza.source_authority == "institution"

    def test_career_chunks_are_editorial_profiles(self):
        doctor = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "zambian_careers"
            and chunk.title.lower() == "career: medical doctor"
        )
        assert doctor.content_type == "career_profile"
        assert doctor.source_authority == "editorial"
        assert doctor.last_verified == "2026-09-11"

    def test_front_matter_overrides_chunk_metadata(self, tmp_path):
        (tmp_path / "custom.md").write_text(
            "---\n"
            "content_type: policy\n"
            "source_authority: regulator\n"
            "last_verified: 2026-09-01\n"
            "institution: unza\n"
            "audience: [counsellor, grade_12]\n"
            "---\n"
            "# Custom note\n\n"
            "Source: https://www.ecz.gov.zm/example\n\n"
            "Custom guidance body.\n",
            encoding="utf-8",
        )
        chunk = load_documents(tmp_path)[0]
        assert chunk.content_type == "policy"
        assert chunk.source_authority == "regulator"
        assert chunk.last_verified == "2026-09-01"
        assert chunk.institution == "unza"
        assert "counsellor" in chunk.audience
        assert chunk.review_due == "2026-11-30"

    def test_retrieve_about_unza_prefers_institution_notes(self):
        ranked = retrieve_chunks("Tell me about UNZA")
        assert ranked
        top, _score = ranked[0]
        assert top.content_type == "institution"
        assert top.institution == "unza"
        assert "about the university of zambia" in top.title.lower()

    def test_retrieve_about_unza(self):
        ranked = retrieve_chunks("Tell me about UNZA")
        assert ranked
        assert any(
            "about the university of zambia" in chunk.title.lower()
            for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "unza" in blob or "university of zambia" in blob
        assert "lusaka" in blob

    def test_retrieve_about_cbu(self):
        ranked = retrieve_chunks("Tell me about Copperbelt University")
        assert ranked
        assert any(
            "about the copperbelt university" in chunk.title.lower()
            for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "cbu" in blob or "copperbelt" in blob
        assert "kitwe" in blob

    def test_retrieve_college_marks_uses_entry_credits(self):
        from career_guidance.services.rag_metadata import classify_intent

        question = "What are the required marks to go to college?"
        assert classify_intent(question) == "programme"
        ranked = retrieve_chunks(question)
        assert ranked
        top, _score = ranked[0]
        assert top.content_type == "programme"
        assert top.doc_id != "teveta-colleges-and-skills"
        assert "icu" not in top.title.lower()
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "credit" in blob
        assert "five" in blob or "grade 6" in blob or "cut-off" in blob or "cutoff" in blob

    def test_chat_college_question_states_limit_and_covers_tevet(self):
        assert is_college_question("What are the required marks to go to college?")
        assert is_college_question("What is TEVET?")
        assert is_college_question("What is TEVETA and can I go to college with GCE?")
        assert is_college_question("How many colleges are in Zambia?")
        assert not is_college_question("Tell me about UNZA")
        assert not is_college_question(
            "Tell me about Zambia University College of Technology"
        )
        result = RAGService().chat("What are the required marks to go to college?")
        lower = result["answer"].lower()
        assert "tevet" in lower
        assert "teveta" in lower
        assert "trade" in lower
        assert "craft" in lower
        assert "bursary" in lower
        assert "evelyn hone" in lower or "nortec" in lower
        assert COLLEGE_SCOPE_NOTE[:50] in result["answer"]
        assert "rule engine" not in lower
        assert "last researched" not in lower
        assert "source of truth" not in lower
        tevet = RAGService().chat("What is TEVET?")
        tevet_lower = tevet["answer"].lower()
        assert "technical education, vocational and entrepreneurship training" in tevet_lower
        assert "skills" in tevet_lower
        assert "what tevet is" in tevet_lower
        assert "authority" in tevet_lower
        assert tevet["citations"]
        assert any(
            "teveta" in (item.get("source") or "").lower()
            or "mots.gov.zm" in (item.get("source") or "").lower()
            or "college" in (item.get("title") or "").lower()
            for item in result["citations"]
        )

    def test_chat_how_many_colleges_in_zambia(self):
        result = RAGService().chat("How many colleges are in Zambia?")
        lower = result["answer"].lower()
        assert "how many colleges are in zambia" in lower
        assert "213" in result["answer"]
        assert "27" in result["answer"]
        assert "93" in result["answer"]
        assert "484" in result["answer"]
        assert "hea" in lower
        assert "teveta" in lower
        assert "lusaka" in lower
        assert "copperbelt" in lower
        assert "gazette" in lower
        assert "last researched" not in lower
        assert any(
            "hea.org.zm" in (item.get("source") or "").lower()
            or "teveta" in (item.get("source") or "").lower()
            or "college" in (item.get("title") or "").lower()
            for item in result["citations"]
        )

    def test_retrieve_teveta_pathway(self):
        ranked = retrieve_chunks("What is TEVETA and can I go to college with GCE?")
        assert ranked
        assert any(
            chunk.doc_id == "teveta-colleges-and-skills" for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "teveta" in blob
        assert "trade" in blob or "college" in blob

    def test_retrieve_aviation_training_in_zambia(self):
        ranked = retrieve_chunks(
            "Where can I study aviation or become a pilot in Zambia?"
        )
        assert ranked
        assert any(
            chunk.doc_id == "aviation-training-zambia" for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "zasti" in blob
        assert "private pilot" in blob or "ppl" in blob
        assert "kenneth kaunda" in blob or "kkia" in blob
        zasti = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "aviation-training-zambia"
            and chunk.title == "Zambia Air Services Training Institute (ZASTI)"
        )
        assert zasti.institution == "zasti"
        assert zasti.last_verified == "2026-09-12"

    def test_retrieve_journalism_training_in_zambia(self):
        ranked = retrieve_chunks(
            "Where can I study journalism in Zambia?"
        )
        assert ranked
        assert any(
            chunk.doc_id == "journalism-training-zambia" for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "zamcom" in blob
        assert "unza" in blob or "media and journalism" in blob
        iba = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "journalism-training-zambia"
            and "regulat" in chunk.title.lower()
        )
        assert "iba" in iba.text.lower()
        zamcom = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "journalism-training-zambia"
            and "zamcom" in chunk.title.lower()
        )
        assert zamcom.institution == "zamcom"
        assert zamcom.last_verified == "2026-09-12"

    def test_retrieve_architecture_training_in_zambia(self):
        ranked = retrieve_chunks(
            "Where can I study architecture or become an architect in Zambia?"
        )
        assert ranked
        assert any(
            chunk.doc_id == "architecture-training-zambia" for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "cbu" in blob or "copperbelt" in blob
        assert "built environment" in blob
        assert "zia" in blob or "zambia institute of architects" in blob
        cbu = next(
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "architecture-training-zambia"
            and "copperbelt" in chunk.title.lower()
        )
        assert cbu.institution == "cbu"
        assert cbu.last_verified == "2026-09-13"

    def test_retrieve_eden_and_zaou(self):
        ranked = retrieve_chunks("Tell me about Eden University")
        assert ranked
        assert any(
            chunk.doc_id == "more-zambian-universities" for chunk, _score in ranked
        )
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "eden" in blob
        assert "barlastone" in blob or "lusaka" in blob

    def test_retrieve_helsb_scholarship_schemes(self):
        ranked = retrieve_chunks(
            "What HELSB scholarships are there besides student loans?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "mauritius" in blob or "cuba" in blob or "bilateral" in blob
        assert "loan" in blob or "scholarship" in blob

    def test_retrieve_unza_campuses(self):
        ranked = retrieve_chunks("What campuses does UNZA have?")
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "great east" in blob
        assert "ridgeway" in blob

    def test_retrieve_career_medical_doctor(self):
        ranked = retrieve_chunks("What does a Medical Doctor do?")
        assert ranked
        assert any(chunk.doc_id == "zambian_careers" for chunk, _score in ranked)
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "medical doctor" in blob
        assert "diagnose" in blob or "patients" in blob

    def test_retrieve_icu_five_credit_floor(self):
        ranked = retrieve_chunks(
            "What are the official undergraduate entry requirements at Information and Communication University?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "icu" in blob or "communication university" in blob
        assert "five credit" in blob or "5 credit" in blob or "at least five" in blob
        assert "source gap" not in blob

    def test_retrieve_mulungushi_engineering_science_rule(self):
        ranked = retrieve_chunks(
            "What credits does Mulungushi University require for engineering?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "mulungushi" in blob
        assert "engineering" in blob
        assert "biology" in blob or "agricultural science" in blob
        assert "review mapping" not in blob

    def test_retrieve_cavendish_medicine_requires_biology(self):
        ranked = retrieve_chunks(
            "What does Cavendish require for Medicine and Nursing?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "cavendish" in blob
        assert "biology" in blob
        assert "chemistry" in blob or "science" in blob

    def test_retrieve_mukuba_education_subject_slots(self):
        ranked = retrieve_chunks(
            "What credits does Mukuba University require for education degrees?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "mukuba" in blob
        assert "education" in blob
        assert "mathematics" in blob or "english" in blob

    def test_retrieve_acu_entrance_exams_not_invented_credits(self):
        ranked = retrieve_chunks(
            "What are Africa Christian University bachelor entry requirements?"
        )
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "acu" in blob or "africa christian" in blob or "african christian" in blob
        assert "entrance exam" in blob or "interview" in blob or "credit table" in blob

    def test_retrieve_what_it_takes_unza(self):
        ranked = retrieve_chunks("What does it take to study at UNZA?")
        assert ranked
        assert any(chunk.doc_id == "what-it-takes-to-study" for chunk, _score in ranked)
        blob = " ".join(
            f"{chunk.title} {chunk.text} {chunk.source}" for chunk, _score in ranked
        ).lower()
        assert "unza" in blob or "university of zambia" in blob
        assert "credit" in blob

    def test_retrieve_what_it_takes_lmmu(self):
        ranked = retrieve_chunks(
            "What does it take to study at Levy Mwanawasa Medical University?"
        )
        assert ranked
        assert any(chunk.doc_id == "what-it-takes-to-study" for chunk, _score in ranked)
        blob = " ".join(
            f"{chunk.title} {chunk.text}" for chunk, _score in ranked
        ).lower()
        assert "lmmu" in blob or "levy mwanawasa" in blob
        assert "credit" in blob

    def test_retrieve_helsb_question(self):
        ranked = retrieve_chunks("How do I apply for a HELSB student loan?")
        assert ranked
        blob = " ".join(
            f"{chunk.title} {chunk.text} {chunk.source}" for chunk, _score in ranked
        ).lower()
        assert "helsb" in blob

    def test_chat_helsb_question_covers_student_loans(self):
        assert is_helsb_loan_question("Tell me about HELSB")
        assert is_helsb_loan_question("How do HELSB student loans work?")
        assert is_helsb_loan_question("Do I need Zambian citizenship to apply for a HELSB loan?")
        assert not is_helsb_loan_question(
            "What HELSB scholarships are there besides student loans?"
        )
        assert not is_helsb_loan_question("Tell me about UNZA")
        result = RAGService().chat("Tell me about HELSB")
        lower = result["answer"].lower()
        assert HELSB_LOAN_SCOPE_NOTE[:40].lower() in lower
        assert "higher education loans and scholarships board" in lower
        assert "portal.helsb.gov.zm" in lower
        assert "green" in lower and "nrc" in lower
        assert "26" in result["answer"]
        assert "100%" in result["answer"] or "100 percent" in lower
        assert "tuition" in lower
        assert "repay" in lower
        assert "university of zambia" in lower or "unza" in lower
        assert "mauritius" not in lower
        assert "rule engine" not in lower
        assert "chat must not" not in lower
        assert "last researched" not in lower
        assert "source of truth" not in lower
        assert "what follows is" not in lower
        assert "what pathstep can and cannot say" not in lower
        with_grades = RAGService().chat(
            "How do HELSB student loans work?",
            grades={
                "English": 3,
                "Mathematics": 2,
                "Physics": 2,
                "Chemistry": 3,
                "Biology": 4,
                "Geography": 3,
            },
        )
        assert "rule engine" not in with_grades["answer"].lower()
        assert result["citations"]
        assert any(
            "helsb" in (item.get("source") or "").lower()
            or "helsb" in (item.get("title") or "").lower()
            for item in result["citations"]
        )

    def test_student_facing_text_strips_authoring_labels(self):
        cleaned = student_facing_text(
            "Last researched: 12 September 2026. HELSB is the loans board.\n\n"
            "## What PathStep can and cannot say\n\n"
            "Chat must not say the student is eligible.\n\n"
            "## Typical loan requirements\n\n"
            "Journalist is a Media career on PathStep. Newsroom work.\n"
            "Advisory floor: 6. Funding flags in the career dataset: none. "
            "These flags are not an award.\n"
        )
        lower = cleaned.lower()
        assert "helsb is the loans board" in lower
        assert "typical loan requirements" in lower
        assert "newsroom work" in lower
        assert "last researched" not in lower
        assert "what pathstep can and cannot say" not in lower
        assert "chat must not" not in lower
        assert "career on pathstep" not in lower
        assert "advisory floor" not in lower
        assert "funding flags" not in lower

    def test_chat_hides_internal_labels(self):
        phrases = (
            "rule engine",
            "chat must not",
            "source of truth",
            "last researched",
            "inherited school",
            "source gap",
            "review mapping",
            "what follows is",
            "what pathstep can and cannot say",
            "how this sits next to pathstep",
            "career on pathstep",
            "funding flags",
            "advisory floor",
            "linked in the citations",
            "pathstep looks at three",
        )
        questions = (
            "Tell me about HELSB",
            "What are the required marks to go to college?",
            "What does a software engineer do?",
            "What are the undergraduate entry requirements for Medicine and Surgery at UNZA?",
            "Where can I study aviation or become a pilot in Zambia?",
        )
        for question in questions:
            result = RAGService().chat(question)
            blob = " ".join(
                [
                    result["answer"],
                    *[
                        f"{item.get('title') or ''} {item.get('excerpt') or ''}"
                        for item in result.get("citations") or []
                    ],
                ]
            ).lower()
            for phrase in phrases:
                assert phrase not in blob, f"{phrase!r} leaked for {question!r}"

    def test_unknown_question_has_no_citations(self):
        rag = RAGService()
        result = rag.chat("What is the weather in Paris tomorrow?")
        assert result["citations"] == []
        assert result["answer"].lower().startswith("i have no information on that")
        assert "only answer" in result["answer"].lower()

    def test_grounded_answer_includes_citations_and_matches(self):
        rag = RAGService()
        result = rag.chat(
            "What scholarships are available at UNZA?",
            grades={"English": 3, "Mathematics": 2},
            matches=[{"career": "Software Engineer"}, {"career": "Civil Engineer"}],
        )
        assert result["citations"]
        assert "Software Engineer" in result["answer"]
        assert any(
            "unza" in (item.get("title", "") + item.get("source", "")).lower()
            or "helsb" in (item.get("title", "") + item.get("source", "")).lower()
            for item in result["citations"]
        )
        assert any(item.get("last_verified") for item in result["citations"])
        assert any(item.get("content_type") for item in result["citations"])
        assert any(item.get("source_authority") for item in result["citations"])

    def test_prompt_includes_grades_matches_and_passages(self):
        prompt = RAGService().build_prompt(
            "Tell me about HELSB",
            grades={"English": 2},
            matches=[{"career": "Nurse"}],
            passages=["HELSB loans are advisory."],
        )
        assert "English: 2" in prompt
        assert "Nurse" in prompt
        assert "HELSB loans are advisory." in prompt
        assert "do not contradict" in prompt.lower()
        assert "guardians" in prompt.lower()

    def test_prompt_includes_recent_chat_history(self):
        prompt = RAGService().build_prompt(
            "What about the second one?",
            history=[
                {"role": "user", "message": "Tell me about HELSB loans"},
                {"role": "assistant", "message": "HELSB is the student loan body."},
            ],
        )
        assert "Recent conversation:" in prompt
        assert "Tell me about HELSB loans" in prompt
        assert "HELSB is the student loan body." in prompt

    def test_empty_corpus_is_unknown(self, tmp_path):
        rag = RAGService(docs_dir=tmp_path)
        result = rag.chat("What scholarships are available at UNZA?")
        assert result["citations"] == []
        assert "don't know" in result["answer"].lower()
        assert "only answer" not in result["answer"].lower()

    def test_gce_sitting_blocks_eligibility_wording(self):
        sitting = sitting_from_grades({"Mathematics": 2, "Biology": 1})
        assert sitting["university_eligible"] is False
        assert forbid_eligibility_claim(sitting, []) is True
        result = RAGService().chat(
            "Am I eligible for UNZA medicine?",
            grades={"Mathematics": 2, "Biology": 1},
            matches=[],
        )
        lower = result["answer"].lower()
        assert "you are eligible" not in lower
        assert "gce" in lower or "school certificate" in lower

    def test_generated_eligibility_claim_is_dropped(self, monkeypatch):
        rag = RAGService()
        monkeypatch.setattr(rag, "_should_generate", lambda: True)
        monkeypatch.setattr(
            rag,
            "_generate_answer",
            lambda _prompt: "You are eligible for UNZA Medicine.",
        )
        result = rag.chat(
            "Am I eligible for UNZA?",
            grades={"Mathematics": 2, "Biology": 1},
            matches=[],
        )
        assert "you are eligible" not in result["answer"].lower()
        assert sanitize_generated_answer(
            "You are eligible for a loan",
            forbid_eligibility=True,
        ) is None

    def test_out_of_domain_questions_are_refused(self):
        assert is_out_of_domain("What is the weather in Paris tomorrow?")
        assert is_out_of_domain("How do I bake sourdough bread at high altitude?")
        assert not is_out_of_domain("How do HELSB student loans work?")
        assert retrieve_chunks("What is the weather in Paris tomorrow?") == []

    def test_greetings_explain_chat_scope(self):
        assert is_greeting("hi")
        assert is_greeting("Hello!")
        assert is_greeting("what can you do")
        assert not is_greeting("How do HELSB student loans work?")
        assert strip_leading_greeting("Hi, how do HELSB student loans work?") == (
            "how do HELSB student loans work?"
        )
        result = RAGService().chat("hi")
        assert result["citations"] == []
        assert result["answer"] == SCOPE_ANSWER
        assert "only answer" in result["answer"].lower()
        assert "helsb" in result["answer"].lower()
        helsb = RAGService().chat("Hi, how do HELSB student loans work?")
        assert helsb["citations"]
        assert "only answer questions about" not in helsb["answer"].lower()

    def test_about_pathstep_explains_the_product(self):
        assert is_about_pathstep("What is PathStep?")
        assert is_about_pathstep("what is path step")
        assert is_about_pathstep("Who are you?")
        assert not is_about_pathstep("How do HELSB student loans work?")
        result = RAGService().chat("What is PathStep?")
        assert result["citations"] == []
        assert result["answer"] == ABOUT_ANSWER
        assert "grade 12" in result["answer"].lower()
        assert "helsb" in result["answer"].lower()
        assert "advisory" in result["answer"].lower()

    def test_answer_length_is_capped(self):
        assert clip_answer("short") == "short"
        long_text = "word " * 800
        clipped = clip_answer(long_text, limit=80)
        assert len(clipped) <= 80
        assert clipped.endswith("…")

    def test_extractive_answer_keeps_markdown_tables(self):
        result = RAGService().chat(
            "What are the undergraduate entry requirements for Medicine and Surgery at UNZA?"
        )
        assert "|" in result["answer"]
        assert "---" in result["answer"]
        assert "\n" in result["answer"]
        assert "Medicine and Surgery" in result["answer"]

    def test_clip_answer_breaks_on_table_row(self):
        table = "| Programme | Requirements |\n|---|---|\n| Law | Five credits |\n| Extra | More text that should be clipped |"
        clipped = clip_answer(table, limit=70)
        assert clipped.endswith("…")
        assert "Extra" not in clipped or clipped.count("\n") >= 1

    def test_ingest_html_and_text(self, tmp_path):
        (tmp_path / "loan.html").write_text(
            "<html><h1>HELSB loans</h1><p>Source: https://www.helsb.gov.zm</p>"
            "<h2>Citizenship</h2><p>Zambian citizenship is typically required.</p></html>",
            encoding="utf-8",
        )
        (tmp_path / "note.txt").write_text(
            "# Note\n\nSource: https://example.org/a\n\nPathStep is advisory.\n",
            encoding="utf-8",
        )
        chunks = ingest_directory(tmp_path)
        titles = {chunk.title for chunk in chunks}
        assert "HELSB loans" in titles or "Citizenship" in titles
        assert any("helsb.gov.zm" in chunk.source for chunk in chunks)
        html_text = extract_text(tmp_path / "loan.html")
        assert "Zambian citizenship" in html_text

    def test_ingest_splits_long_markdown(self, tmp_path):
        from career_guidance.services.rag_ingest import MAX_CHUNK_CHARS

        paragraphs = "\n\n".join(
            f"Paragraph {index} " + ("guidance notes " * 40) for index in range(8)
        )
        (tmp_path / "long.md").write_text(
            f"# Long note\n\nSource: https://example.org/long\n\n{paragraphs}\n",
            encoding="utf-8",
        )
        chunks = ingest_directory(tmp_path)
        assert len(chunks) >= 2
        assert all(len(chunk.text) <= MAX_CHUNK_CHARS + 50 for chunk in chunks)

    def test_chroma_roundtrip(self, tmp_path):
        from career_guidance.services.rag_store import query_chroma, upsert_chunks

        chroma_dir = tmp_path / "chroma"
        chunks = [
            chunk
            for chunk in load_documents()
            if chunk.doc_id == "helsb-student-loans"
            and chunk.content_type == "funding"
        ][:4]
        if not chunks:
            pytest.skip("HELSB corpus chunk missing")
        stored = upsert_chunks(chunks, persist_dir=chroma_dir)
        assert stored == len(chunks)
        hits = query_chroma(
            "HELSB student loan citizenship",
            persist_dir=chroma_dir,
            min_similarity=0.0,
        )
        assert hits
        assert any("helsb" in f"{chunk.title} {chunk.text}".lower() for chunk, _score in hits)
        assert any(chunk.content_type == "funding" for chunk, _score in hits)
        stored_dates = {chunk.last_verified for chunk in chunks if chunk.last_verified}
        assert stored_dates
        assert any(chunk.last_verified in stored_dates for chunk, _score in hits)

    def test_citations_only_use_http_sources(self, tmp_path):
        (tmp_path / "note.md").write_text(
            "# Note\n\nSource: not-a-url\n\nHELSB loans are advisory.\n",
            encoding="utf-8",
        )
        result = RAGService(docs_dir=tmp_path).chat("How do HELSB loans work?")
        assert result["citations"]
        assert all(
            (not item["source"]) or item["source"].startswith(("http://", "https://"))
            for item in result["citations"]
        )
