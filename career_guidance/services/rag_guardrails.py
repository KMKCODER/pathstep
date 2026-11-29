"""Safety checks for RAG chat. Retrieval is local; the LLM is optional."""

from __future__ import annotations

import re

from .grade_rules import classify_ecz_results
from .subjects import normalize_grades

MAX_QUESTION_CHARS = 500
MAX_MATCHES_IN_CONTEXT = 5
MAX_ANSWER_CHARS = 1600
COLLEGE_ANSWER_CHARS = 9000
HELSB_ANSWER_CHARS = 12000

DOMAIN_TERMS = {
    "zambia",
    "zambian",
    "ecz",
    "helsb",
    "unza",
    "cbu",
    "mulungushi",
    "lmmu",
    "lamu",
    "unilus",
    "kmu",
    "knu",
    "grade",
    "grades",
    "credit",
    "credits",
    "university",
    "universities",
    "career",
    "careers",
    "admission",
    "admissions",
    "loan",
    "loans",
    "scholarship",
    "scholarships",
    "school",
    "certificate",
    "gce",
    "nursing",
    "medicine",
    "engineering",
    "funding",
    "pathstep",
    "northrise",
    "chalimbana",
    "mukuba",
    "rusangu",
    "cavendish",
    "apex",
    "study",
    "studying",
    "programme",
    "programmes",
    "program",
    "programs",
    "course",
    "courses",
    "degree",
    "college",
    "colleges",
    "results",
    "subject",
    "subjects",
    "student",
    "apply",
    "teveta",
    "tevet",
    "trades",
    "apprenticeship",
    "unicaf",
    "unic",
    "zaou",
    "eden",
    "palabana",
    "campus",
    "campuses",
    "fee",
    "fees",
    "tuition",
    "intake",
    "intakes",
    "deadline",
    "deadlines",
    "doctor",
    "nurse",
    "pharmacist",
    "engineer",
    "teacher",
    "lawyer",
    "accountant",
}

ELIGIBILITY_CLAIM = re.compile(
    r"\b("
    r"you are eligible|you're eligible|you qualify|you will be admitted|"
    r"you are university-eligible|you can be admitted|guaranteed admission|"
    r"you will get (a |the )?(loan|scholarship)"
    r")\b",
    re.IGNORECASE,
)

ELIGIBILITY_QUESTION = re.compile(
    r"\b(eligib|qualify|admission|requirements?|credits?|helsb|loan|"
    r"apply|gce|school certificate|cut[- ]?off)\b",
    re.IGNORECASE,
)

LAYER_NOTE = (
    "PathStep looks at three different things: (1) your Grade 12 sitting "
    "(School Certificate vs GCE - GCE here means the sitting is not a full School Certificate), "
    "(2) the subject Credits a programme asks for, and (3) HELSB student-loan rules. "
    "Passing one check is not a pass on the others."
)

INTERNAL_CHAT_TITLES = frozenset(
    {
        "conventions",
        "what pathstep can and cannot say",
        "how this sits next to pathstep",
        "how this sits next to pathstep careers",
        "how to use this guidance",
        "how to use these notes with pathstep",
    }
)
LAST_RESEARCHED_CLAUSE = re.compile(
    r"Last researched:\s*\d{1,2}\s+[A-Za-z]+\s+\d{4}\.?\s*",
    re.IGNORECASE,
)
AUTHORING_SENTENCE = re.compile(
    r"[^.!?\n]*(?:"
    r"do not invent|do not add english|do not tell a student|"
    r"pathstep must not|the rule engine|rule engine|"
    r"sampled in this pass|source-backed eligibility corpus|"
    r"these flags are not an award|chat must not|"
    r"what follows is the|funding flags in the career|"
    r"example institutions on pathstep|advisory floor:|"
    r"light advisory|ask chat about|in this research pass|"
    r"do not infer eligibility|university matching on pathstep|"
    r"linked in the citations|pathstep guidance notes|"
    r"source of truth"
    r")[^.!?]*[.!?]?\s*",
    re.IGNORECASE,
)
CAREER_ON_PATHSTEP = re.compile(
    r"^[A-Za-z0-9 ()/&'.,+-]+ is a [A-Za-z ]+ career on PathStep\.\s*",
    re.MULTILINE,
)
STATUS_CELL = re.compile(
    r"(?i)inherited[^|]*|source gap[^|]*|review mapping[^|]*|"
    r"programme category|programme-specific|school-specific|"
    r"school category|general undergraduate rule|general bachelor rule|"
    r"programme-page rule|programme/school rule"
)

SCOPE_ANSWER = (
    "Hi - I only answer questions about **Zambian Grade 12 careers**, "
    "university entry requirements, ECZ (exam) results, HELSB student loans or scholarships, "
    "and TEVET / college skills pathways.\n\n"
    "You can ask about:\n"
    "- What a programme usually asks for (for example UNZA Medicine or CBU engineering)\n"
    "- What a listed career involves (for example Medical Doctor or Software Engineer)\n"
    "- School Certificate versus GCE sitting\n"
    "- HELSB student loans, HELSB scholarship calls, and TEVET bursaries, in plain language\n"
    "- Campuses, typical next steps, and skills-college routes after Grade 12\n\n"
    "I cannot help with general chat, news, or topics outside Zambian education. "
    "This is guidance for students and guardians - not an official decision."
)

ABOUT_ANSWER = (
    "**PathStep** is an advisory career-guidance tool for Zambian Grade 12 students "
    "and the guardians who support them.\n\n"
    "It helps you:\n"
    "- Enter or upload ECZ Grade 12 results and see ranked career matches\n"
    "- Compare Zambian universities using public ranking lists (uniRank and EduRank)\n"
    "- Check HELSB student-loan readiness before you apply\n"
    "- Ask follow-up questions about programmes, admissions, scholarships, and next steps\n\n"
    "Answers use official notes where possible and everyday language. PathStep does **not** "
    "admit you to a university, award a HELSB loan, or replace ECZ, university, or "
    "HELSB decisions. Confirm details on the official sites before you apply."
)

HELSB_LOAN_SCOPE_NOTE = (
    "**HELSB** is the **Higher Education Loans and Scholarships Board**. "
    "This answer is about **undergraduate GRZ student loans** (money you repay). "
    "HELSB also advertises separate scholarships - those are a different scheme. "
    "Confirm the current advert on https://www.helsb.gov.zm and apply on "
    "https://portal.helsb.gov.zm/."
)

COLLEGE_SCOPE_NOTE = (
    "**TEVET** is Zambia’s skills pathway - technical education, vocational "
    "and entrepreneurship training - regulated by **TEVETA**. "
    "PathStep does not keep a full college prospectus or fee list. "
    "Confirm the current college advert with TEVETA or the college before you apply."
)

COLLEGE_WORD = re.compile(r"\bcolleges?\b", re.IGNORECASE)
TEVET_WORD = re.compile(r"\b(teveta|tevet)\b", re.IGNORECASE)
HELSB_WORD = re.compile(
    r"\bhelsb\b|higher education loans?(?:\s+and\s+scholarships?)?\s+board",
    re.IGNORECASE,
)
HELSB_LOAN_HINT = re.compile(r"\b(?:student|grz)\s+loans?\b|\bloans?\b", re.IGNORECASE)
HELSB_SCHOLARSHIP_FOCUS = re.compile(
    r"""
    scholarships?\s+besides
    |besides\s+(?:student\s+)?loans?
    |\b(?:mauritius|cuba|cuban|romania|romanian|egypt|egyptian|azerbaijan|heydar|bilateral)\b
    """,
    re.IGNORECASE | re.VERBOSE,
)
SCHOLARSHIP_WORD = re.compile(r"\bscholarships?\b", re.IGNORECASE)
UNIVERSITY_COLLEGE_NAME = re.compile(
    r"university college of technology|\bzuct\b|\bzut\b",
    re.IGNORECASE,
)

GREETING = re.compile(
    r"""
    ^\s*(
        (?:hi|hii+|hello|hey|yo|hiya|howdy)
            (?:\s+(?:there|pathstep))?
            (?:\s*,?\s+(?:how\s+are\s+you(?:\s+doing)?))?
        |good\s+(?:morning|afternoon|evening|day|night)
            (?:\s+pathstep)?
        |how\s+are\s+you(?:\s+doing)?
        |what'?s\s+up|sup
        |thanks(?:\s+(?:a\s+lot|so\s+much))?
        |thank\s+you(?:\s+(?:so\s+much))?
        |thx|ty
        |ok(?:ay)?|cool|great
        |please\s+help|help(?:\s+me)?
        |what(?:'?s|\s+is)\s+your\s+name
        |what\s+can\s+you\s+(?:do|help\s+with)
        |what\s+do\s+you\s+do
    )\s*[!.?]*\s*$
    """,
    re.IGNORECASE | re.VERBOSE,
)

LEADING_GREETING = re.compile(
    r"^\s*(?:hi|hii+|hello|hey|yo|hiya|howdy)(?:\s+(?:there|pathstep))?\s*[,!.]+\s+",
    re.IGNORECASE,
)

ABOUT_QUESTION = re.compile(
    r"""
    ^\s*(
        what(?:'?s|\s+is)\s+path\s*step
        |who\s+(?:is|are)\s+path\s*step
        |who\s+are\s+you
        |tell\s+me\s+about\s+path\s*step
        |about\s+path\s*step
        |what\s+does\s+path\s*step\s+do
        |explain\s+path\s*step
    )\s*[!.?]*\s*$
    """,
    re.IGNORECASE | re.VERBOSE,
)


def clip_question(question: str) -> str:
    """Collapse whitespace and cap length before retrieval."""
    return " ".join(str(question or "").split())[:MAX_QUESTION_CHARS]


def clip_answer(answer: str, limit: int | None = None) -> str:
    """Trim long answers on a newline or word boundary and add an ellipsis."""
    from django.conf import settings

    ceiling = limit if limit is not None else getattr(settings, "RAG_MAX_ANSWER_CHARS", MAX_ANSWER_CHARS)
    text = (answer or "").strip()
    if len(text) <= ceiling:
        return text
    window = text[: max(1, ceiling - 1)]
    newline = window.rfind("\n")
    if newline >= max(40, ceiling // 4):
        trimmed = window[:newline].rstrip()
    else:
        trimmed = window.rsplit(" ", 1)[0]
    return f"{trimmed}…"


def is_greeting(question: str) -> bool:
    """True for short hello/thanks messages that should get the scope reply."""
    text = " ".join(str(question or "").split())
    if not text or len(text) > 100:
        return False
    return bool(GREETING.match(text))


def is_about_pathstep(question: str) -> bool:
    """True for 'what is PathStep' style questions (fixed ABOUT_ANSWER)."""
    text = " ".join(str(question or "").split())
    if not text or len(text) > 120:
        return False
    return bool(ABOUT_QUESTION.match(text))


def is_college_question(question: str) -> bool:
    """True for college / TEVET questions (not a named university college such as ZUT)."""
    text = str(question or "")
    if UNIVERSITY_COLLEGE_NAME.search(text):
        return False
    return bool(COLLEGE_WORD.search(text) or TEVET_WORD.search(text))


def is_helsb_loan_question(question: str) -> bool:
    """True for HELSB / student-loan questions, not bilateral scholarship calls."""
    text = str(question or "")
    if HELSB_SCHOLARSHIP_FOCUS.search(text):
        return False
    if HELSB_WORD.search(text):
        if SCHOLARSHIP_WORD.search(text) and not HELSB_LOAN_HINT.search(text):
            return False
        return True
    return bool(re.search(r"\b(?:student|grz)\s+loans?\b", text, re.IGNORECASE))


def strip_leading_greeting(question: str) -> str:
    """Drop a leading 'Hi,' so 'Hi, how do HELSB loans work?' still retrieves."""
    text = str(question or "").strip()
    stripped = LEADING_GREETING.sub("", text, count=1).strip()
    return stripped or text


def is_out_of_domain(question: str) -> bool:
    """Refuse questions with no Zambian education / career / funding terms."""
    from .career_data import load_careers
    from .rag_corpus import tokenize

    tokens = set(tokenize(question))
    if tokens & DOMAIN_TERMS:
        return False
    if is_eligibility_question(question):
        return False
    career_terms: set[str] = set()
    for career in load_careers():
        career_terms.update(tokenize(career.get("career") or ""))
        career_terms.update(tokenize(career.get("career_field") or ""))
    if tokens & career_terms:
        return False
    return True


def question_too_long(question: str) -> bool:
    return len(str(question or "").strip()) > MAX_QUESTION_CHARS


def sitting_from_grades(grades: dict | None) -> dict | None:
    """Classify the student's sitting (School Certificate / GCE / fail / absent)."""
    if not grades:
        return None
    sitting = normalize_grades(grades)
    if not sitting:
        return None
    return classify_ecz_results(sitting)


def forbid_eligibility_claim(sitting: dict | None, matches: list | None) -> bool:
    """True when the rule engine has not cleared this sitting for university."""
    if sitting and sitting.get("university_eligible") is False:
        return True
    if sitting and sitting.get("status") in {"gce", "fail", "absent"}:
        return True
    if matches is not None and sitting and not sitting.get("university_eligible"):
        return True
    return False


def limit_matches(matches: list | None) -> list:
    """Cap matches injected into the chat prompt."""
    if not isinstance(matches, list):
        return []
    return matches[:MAX_MATCHES_IN_CONTEXT]


def is_eligibility_question(question: str) -> bool:
    """True when the user is asking about qualify / credits / loans / cut-offs."""
    return bool(ELIGIBILITY_QUESTION.search(question or ""))


def is_internal_chat_title(title: str) -> bool:
    """True for authoring headings that students should not see."""
    heading = (title or "").strip().lower()
    if heading in INTERNAL_CHAT_TITLES:
        return True
    return (
        heading.startswith("how this sits")
        or heading.startswith("what pathstep can")
        or heading.startswith("how to use these notes")
    )


def _drop_status_column(text: str) -> str:
    """Remove the Status column from eligibility tables."""
    lines = (text or "").splitlines()
    if not lines:
        return text
    header = next((line for line in lines if "|" in line and "status" in line.lower()), None)
    if not header:
        return text
    cells = [cell.strip() for cell in header.strip().strip("|").split("|")]
    try:
        status_at = next(i for i, cell in enumerate(cells) if cell.lower() == "status")
    except StopIteration:
        return text

    cleaned: list[str] = []
    for line in lines:
        if "|" not in line:
            cleaned.append(line)
            continue
        parts = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(parts) > status_at:
            parts.pop(status_at)
        cleaned.append("| " + " | ".join(parts) + " |")
    return "\n".join(cleaned)


def student_facing_text(text: str) -> str:
    """Strip research stamps, status labels, and authoring notes from chat text."""
    raw = text or ""
    if not raw.strip():
        return ""
    pieces: list[str] = []
    for part in re.split(r"(?=^#{1,3}\s+)", raw, flags=re.MULTILINE):
        if not part.strip():
            continue
        first = part.lstrip().splitlines()[0]
        heading = re.sub(r"^#{1,3}\s+", "", first).strip()
        if is_internal_chat_title(heading):
            continue
        pieces.append(part)
    cleaned = "".join(pieces) or raw
    cleaned = LAST_RESEARCHED_CLAUSE.sub("", cleaned)
    cleaned = CAREER_ON_PATHSTEP.sub("", cleaned)
    cleaned = AUTHORING_SENTENCE.sub("", cleaned)
    cleaned = _drop_status_column(cleaned)
    cleaned = STATUS_CELL.sub("", cleaned)
    cleaned = re.sub(r"\s+\|", " |", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def sitting_guardrail_text(sitting: dict | None) -> str:
    """Sitting status in student language (also used inside the LLM prompt)."""
    if not sitting:
        return ""
    summary = sitting.get("summary") or (
        "This sitting is not treated as ready for university matching."
    )
    if sitting.get("university_eligible"):
        return (
            f"{summary} Universities still apply their own programme Credits. "
            "This is not an offer."
        )
    return (
        f"{summary} Most university programmes and HELSB loans need a "
        "School Certificate sitting. Confirm with the university and HELSB."
    )


def sitting_note_for_chat(sitting: dict | None) -> str:
    """Student-visible warning only when the sitting is not university-ready."""
    if not sitting or sitting.get("university_eligible"):
        return ""
    return sitting_guardrail_text(sitting)


def sanitize_generated_answer(answer: str | None, *, forbid_eligibility: bool) -> str | None:
    """Drop LLM text that claims eligibility when the sitting is not ready."""
    text = clip_answer(student_facing_text((answer or "").strip()))
    if not text:
        return None
    if forbid_eligibility and ELIGIBILITY_CLAIM.search(text):
        return None
    return text


def safe_citation_source(source: str | None) -> str:
    """Only http(s) URLs are shown as citation links."""
    url = (source or "").strip()
    if url.startswith("https://") or url.startswith("http://"):
        return url
    return ""
