"""HTTP views: landing page, policy pages, and JSON APIs for matching and chat.

JSON POST endpoints are csrf_exempt because the static JS client sends fetch()
bodies (not Django form posts). File type/size and payload checks still apply.
"""

import json
import uuid
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from .models import ChatHistory, UserSession
from .services.career_data import (
    get_manual_entry_subjects,
    get_subject_groups,
    get_supported_interests,
    get_supported_subjects,
    load_careers,
)
from .services.career_engine import CareerRecommendationEngine
from .services.ecz_points import calculate_ecz_points
from .services.grade_rules import validate_matching_grades
from .services.helsb_service import HELSBEligibilityChecker
from .services.ocr_service import OCRService
from .services.rag_guardrails import MAX_QUESTION_CHARS, question_too_long
from .services.rag_service import MAX_HISTORY_TURNS, RAGService
from .services.report_service import build_match_report_pdf
from .services.university_data import (
    get_helsb_recognized_institutions,
    get_ranking_sources,
    load_universities,
    rankings_disclaimer,
)


def _get_or_create_session(request) -> UserSession | None:
    """Attach an anonymous DB session when possible; never block core API flows."""
    try:
        session_id = request.session.get("career_session_id")
        if session_id:
            try:
                return UserSession.objects.get(session_id=uuid.UUID(session_id))
            except (UserSession.DoesNotExist, ValueError):
                pass
        user_session = UserSession.objects.create()
        request.session["career_session_id"] = str(user_session.session_id)
        return user_session
    except Exception:
        # Matching / OCR / chat should still succeed if migrations or DB are unavailable.
        return None


def _recent_chat_history(user_session: UserSession | None) -> list[dict]:
    """Last few persisted turns for RAG follow-up context."""
    if user_session is None:
        return []
    try:
        rows = list(
            ChatHistory.objects.filter(session=user_session).order_by("-timestamp")[
                :MAX_HISTORY_TURNS
            ]
        )
        rows.reverse()
        return [{"role": row.role, "message": row.message} for row in rows]
    except Exception:
        return []


def _persist_chat_turn(
    user_session: UserSession | None,
    role: str,
    message: str,
    citations: list | None = None,
) -> None:
    """Best-effort write; chat answers still return if persistence fails."""
    if user_session is None or not message:
        return
    try:
        ChatHistory.objects.create(
            session=user_session,
            role=role,
            message=message,
            citations_json=citations or [],
        )
    except Exception:
        return


def _chat_history_payload(request) -> dict:
    """Session messages for the UI restore path."""
    user_session = _get_or_create_session(request)
    if user_session is None:
        return {"messages": []}
    try:
        rows = ChatHistory.objects.filter(session=user_session).order_by("timestamp")
        return {
            "messages": [
                {
                    "role": row.role,
                    "message": row.message,
                    "citations": row.citations_json or [],
                    "timestamp": row.timestamp.isoformat(),
                }
                for row in rows
            ]
        }
    except Exception:
        return {"messages": []}


def index(request):
    """Render the PathStep landing page and grade tools."""
    return render(
        request,
        "index.html",
        {
            "subjects": get_supported_subjects(),
            "manual_subjects": get_manual_entry_subjects(),
            "manual_subject_groups": get_subject_groups(),
            "interest_options": get_supported_interests(),
            "universities": load_universities(),
            "ranking_sources": get_ranking_sources(),
            "rankings_disclaimer": rankings_disclaimer(),
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
        },
    )


@require_GET
def helsb_page(request):
    """Standalone advisory HELSB loan checker (same pattern as policy pages)."""
    return render(
        request,
        "helsb.html",
        {"helsb_institutions": get_helsb_recognized_institutions()},
    )


POLICY_LAST_UPDATED = "26 July 2026"


@require_GET
def privacy_policy(request):
    sections = [
        {
            "heading": "What we collect",
            "paragraphs": [
                "PathStep processes the information you provide to generate career guidance: "
                "ECZ subject grades (typed in or extracted from an uploaded results slip), "
                "HELSB eligibility answers, and chat questions.",
            ],
            "items": [
                "Uploaded results slips are processed for OCR and deleted immediately after grade extraction.",
                "Grades and matches are held in an anonymous browser session, not linked to your name.",
                "We do not ask for or store your name, NRC number, or contact details.",
            ],
        },
        {
            "heading": "How we use your information",
            "paragraphs": [
                "Your grades are used only to compute career matches and to give the chat "
                "assistant context for follow-up questions. HELSB answers are used only to "
                "produce an advisory eligibility summary and are not transmitted to HELSB.",
            ],
        },
        {
            "heading": "Data retention and sharing",
            "paragraphs": [
                "Session data is stored in a local database for the duration of your session "
                "and routine housekeeping. We do not sell or share your data with third parties. "
                "Chat questions may be processed by an AI language-model provider to generate answers.",
            ],
        },
        {
            "heading": "Your choices",
            "paragraphs": [
                "You can use manual entry instead of uploading a results slip, clear your grades "
                "at any time, and close your browser session to end data collection.",
            ],
        },
    ]
    return render(
        request,
        "policy.html",
        {"title": "Privacy Policy", "last_updated": POLICY_LAST_UPDATED, "sections": sections},
    )


@require_GET
def terms_of_use(request):
    sections = [
        {
            "heading": "Acceptance of terms",
            "paragraphs": [
                "By using PathStep you agree to these terms. PathStep is a student "
                "project that provides advisory career guidance for Zambian Grade 12 learners.",
            ],
        },
        {
            "heading": "Permitted use",
            "paragraphs": ["You agree to use PathStep only for personal career exploration."],
            "items": [
                "Do not upload documents that belong to another person without their consent.",
                "Do not attempt to disrupt, overload, or reverse-engineer the service.",
                "Do not use the chat for topics unrelated to education and careers.",
            ],
        },
        {
            "heading": "No guarantee of admission or funding",
            "paragraphs": [
                "Career matches, university rankings, and HELSB eligibility results are advisory. "
                "Admission and loan decisions are made solely by institutions, ECZ, and HELSB. "
                "Always verify requirements with the official bodies before acting.",
            ],
        },
        {
            "heading": "Intellectual property and liability",
            "paragraphs": [
                "PathStep content is provided for educational use. University ranking data is "
                "credited to uniRank and EduRank. The service is provided \"as is\" without "
                "warranties; the team is not liable for decisions made from its output.",
            ],
        },
    ]
    return render(
        request,
        "policy.html",
        {"title": "Terms of Use", "last_updated": POLICY_LAST_UPDATED, "sections": sections},
    )


@require_GET
def disclaimer(request):
    sections = [
        {
            "heading": "Advisory guidance only",
            "paragraphs": [
                "PathStep recommendations are generated by rules and AI models from the "
                "information you supply. They are a starting point for research, not a "
                "professional careers assessment.",
            ],
        },
        {
            "heading": "Verify with official sources",
            "paragraphs": [
                "Entry requirements, programme availability, fees, and loan conditions change. "
                "Confirm details directly with universities, the Examinations Council of Zambia, "
                "and the Higher Education Loans and Scholarships Board (HELSB) before applying.",
            ],
        },
        {
            "heading": "Rankings attribution",
            "paragraphs": [
                "University ranks shown are published by uniRank (unirank.org) and EduRank "
                "(edurank.org). PathStep displays them for comparison; methodologies differ "
                "and neither is an official Zambian government league table.",
            ],
        },
        {
            "heading": "OCR accuracy",
            "paragraphs": [
                "Grades extracted from an uploaded results slip may contain errors. Review the "
                "extracted grades before generating matches.",
            ],
        },
    ]
    return render(
        request,
        "policy.html",
        {"title": "Disclaimer", "last_updated": POLICY_LAST_UPDATED, "sections": sections},
    )


@require_GET
def health(request):
    """JSON liveness/readiness check for load balancers and the RAG API."""
    docs_dir = Path(settings.DOCUMENTS_DIR)
    chroma_dir = Path(settings.CHROMA_DIR)
    corpus_files = 0
    if docs_dir.exists():
        corpus_files = sum(
            1
            for path in docs_dir.iterdir()
            if path.is_file() and path.suffix.lower() in {".md", ".txt", ".html", ".htm", ".pdf"}
        )
    return JsonResponse(
        {
            "status": "ok",
            "service": "pathstep",
            "rag": {
                "corpus": corpus_files > 0,
                "documents": corpus_files,
                "chroma": chroma_dir.exists() and any(chroma_dir.iterdir()),
                "llm_configured": bool(settings.OPENAI_API_KEY),
            },
        }
    )


@require_GET
def careers_list(request):
    """Full career database used by the matching engine."""
    return JsonResponse({"careers": load_careers()})


@require_GET
def subjects_list(request):
    """Supported ECZ subject names for manual entry and OCR canonicalisation."""
    return JsonResponse({"subjects": get_supported_subjects()})


@require_GET
def universities_list(request):
    """Curated university ranks plus source citations and disclaimer."""
    return JsonResponse(
        {
            "universities": load_universities(),
            "sources": get_ranking_sources(),
            "disclaimer": rankings_disclaimer(),
        }
    )


@csrf_exempt
@require_http_methods(["POST"])
def upload(request):
    """Upload a results slip image for OCR processing."""
    ocr = OCRService()
    uploaded = request.FILES.get("file")

    if not uploaded:
        return JsonResponse({"error": "No file uploaded"}, status=400)

    error = ocr.validate_file(uploaded.name, uploaded.size)
    if error:
        return JsonResponse({"error": error}, status=400)

    upload_dir = settings.MEDIA_ROOT
    upload_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(uploaded.name).suffix.lower()
    dest = upload_dir / f"{uuid.uuid4().hex}{suffix}"
    try:
        with dest.open("wb") as f:
            for chunk in uploaded.chunks():
                f.write(chunk)
        grades = ocr.extract_from_file(dest)
    finally:
        dest.unlink(missing_ok=True)

    if not grades:
        if suffix == ".pdf" and not ocr.pdf_reader_available():
            error = (
                "PDF reading is not available on this server. "
                "Upload a JPG/PNG photo of the slip, or enter grades manually."
            )
        else:
            error = (
                "Could not extract subject grades. "
                "For PDFs, use a text-based ECZ results slip or a scanned page. "
                "Otherwise try a clearer JPG/PNG photo or enter grades manually."
            )
        return JsonResponse(
            {
                "error": error,
                "grades": {},
            },
            status=422,
        )

    _get_or_create_session(request)
    return JsonResponse(
        {
            "grades": grades,
            "count": len(grades),
            "message": "Review and edit the extracted grades, then get career matches.",
        }
    )


@csrf_exempt
@require_http_methods(["POST"])
def manual_entry(request):
    """Submit grades manually and return career matches."""
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    grades = payload.get("grades", {})
    interests = payload.get("interests", [])

    if not grades:
        return JsonResponse({"error": "grades field is required"}, status=400)

    ok_result = validate_matching_grades(grades)
    if not ok_result["ok"]:
        return JsonResponse(
            {
                "error": ok_result["error"],
                "issues": ok_result["issues"],
                "checks": ok_result["checks"],
                "rules": ok_result["rules"],
                "certificate": ok_result.get("certificate"),
            },
            status=400,
        )

    engine = CareerRecommendationEngine()
    matches = engine.recommend(grades, interests=interests)
    ecz_summary = calculate_ecz_points(grades)
    ecz_summary["certificate"] = ok_result.get("certificate")

    _get_or_create_session(request)
    return JsonResponse(
        {"grades": grades, "matches": matches, "ecz_summary": ecz_summary}
    )


@csrf_exempt
@require_http_methods(["POST"])
def helsb_check(request):
    """Advisory HELSB loan eligibility check."""
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    result = HELSBEligibilityChecker().check(payload)
    _get_or_create_session(request)
    return JsonResponse(result)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def chat(request):
    """RAG chat: POST a question; GET restores session history."""
    if request.method == "GET":
        return JsonResponse(_chat_history_payload(request))

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    question = payload.get("question", "").strip()
    if not question:
        return JsonResponse({"error": "question field is required"}, status=400)
    if question_too_long(question):
        return JsonResponse(
            {
                "error": (
                    f"Question is too long. Please keep it to {MAX_QUESTION_CHARS} characters."
                )
            },
            status=400,
        )

    grades = payload.get("grades")
    matches = payload.get("matches")
    user_session = _get_or_create_session(request)
    history = _recent_chat_history(user_session)

    rag = RAGService()
    result = rag.chat(question, grades=grades, matches=matches, history=history)

    _persist_chat_turn(user_session, "user", question)
    _persist_chat_turn(
        user_session,
        "assistant",
        result.get("answer") or "",
        result.get("citations") or [],
    )
    return JsonResponse(result)


@csrf_exempt
@require_http_methods(["POST"])
def match_report(request):
    """Download a text-only PDF report of career match results."""
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    matches = payload.get("matches")
    if not isinstance(matches, list) or not matches:
        return JsonResponse(
            {"error": "matches field is required and must be a non-empty list"},
            status=400,
        )

    pdf_bytes = build_match_report_pdf(
        matches=matches,
        ecz_summary=payload.get("ecz_summary"),
        grades=payload.get("grades"),
        interests=payload.get("interests"),
    )

    _get_or_create_session(request)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = (
        'attachment; filename="pathstep-career-match-report.pdf"'
    )
    return response
