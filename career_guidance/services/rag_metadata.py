"""Chunk metadata for PathStep RAG: type, authority, freshness, institution."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from functools import lru_cache
from urllib.parse import urlparse

CONTENT_TYPES = frozenset(
    {
        "policy",
        "programme",
        "career_profile",
        "faq",
        "funding",
        "labour_market",
        "regulation",
        "institution",
        "guidance",
    }
)
SOURCE_AUTHORITIES = frozenset(
    {
        "official",
        "regulator",
        "professional_body",
        "institution",
        "employer",
        "research",
        "editorial",
    }
)
REVIEW_WINDOW_DAYS = 90
CORPUS_VERIFIED = "2026-09-11"
DEFAULT_AUDIENCE = ("grade_12", "school_leaver")

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
LAST_RESEARCHED = re.compile(
    r"Last researched:\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
    re.IGNORECASE,
)
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# File-level defaults. Title/URL inference can override type and authority.
DOC_DEFAULTS: dict[str, dict] = {
    "about-zambian-universities": {
        "content_type": "institution",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
    },
    "more-zambian-universities": {
        "content_type": "institution",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
    },
    "public-universities": {
        "content_type": "institution",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
    },
    "zambian_undergraduate_eligibility_corpus": {
        "content_type": "programme",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
    },
    "what-it-takes-to-study": {
        "content_type": "programme",
        "source_authority": "institution",
        "last_verified": "2026-09-10",
    },
    "unza-admissions": {
        "content_type": "programme",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
        "institution": "unza",
    },
    "helsb-student-loans": {
        "content_type": "funding",
        "source_authority": "official",
        "last_verified": "2026-09-12",
    },
    "scholarships-and-funding": {
        "content_type": "funding",
        "source_authority": "official",
        "last_verified": CORPUS_VERIFIED,
    },
    "campuses-fees-intakes-deadlines": {
        "content_type": "funding",
        "source_authority": "institution",
        "last_verified": CORPUS_VERIFIED,
    },
    "teveta-colleges-and-skills": {
        "content_type": "guidance",
        "source_authority": "regulator",
        "last_verified": "2026-09-12",
    },
    "aviation-training-zambia": {
        "content_type": "guidance",
        "source_authority": "regulator",
        "last_verified": "2026-09-12",
    },
    "journalism-training-zambia": {
        "content_type": "guidance",
        "source_authority": "institution",
        "last_verified": "2026-09-12",
    },
    "architecture-training-zambia": {
        "content_type": "guidance",
        "source_authority": "institution",
        "last_verified": "2026-09-13",
    },
    "ecz-grade-12-results": {
        "content_type": "policy",
        "source_authority": "regulator",
        "last_verified": CORPUS_VERIFIED,
    },
    "after-grade-12-next-steps": {
        "content_type": "guidance",
        "source_authority": "editorial",
        "last_verified": CORPUS_VERIFIED,
    },
    "zambian_careers": {
        "content_type": "career_profile",
        "source_authority": "editorial",
        "last_verified": CORPUS_VERIFIED,
        "audience": ("grade_12", "school_leaver", "graduate"),
    },
}

EXTRA_INSTITUTION_ALIASES: tuple[tuple[str, str], ...] = (
    ("university of zambia", "unza"),
    ("copperbelt university", "cbu"),
    ("the copperbelt university", "cbu"),
    ("levy mwanawasa medical university", "lmmu"),
    ("levy mwanawasa", "lmmu"),
    ("mulungushi university", "mulungushi"),
    ("kwame nkrumah university", "knu"),
    ("university of lusaka", "unilus"),
    ("zcas university", "zcas"),
    ("unicaf university", "unic"),
    ("unicaf", "unic"),
    ("zambian open university", "zaou"),
    ("eden university", "eden"),
    ("palabana university", "palabana"),
    ("zambia university of technology", "zut"),
    ("zambia university college of technology", "zut"),
    ("university of africa", "uoa"),
    ("chreso university", "chreso"),
    ("chreso", "chreso"),
    ("zambia air services training institute", "zasti"),
    ("zasti", "zasti"),
    ("zambia institute of mass communication", "zamcom"),
    ("zamcom", "zamcom"),
    ("zambia institute of architects", "zia"),
    ("zia", "zia"),
    ("school of the built environment", "cbu"),
    ("unic", "unic"),
    ("zaou", "zaou"),
    ("zut", "zut"),
)

REGULATOR_MARKERS = (
    "ecz.gov.zm",
    "hea.org.zm",
    "teveta.org.zm",
    "zaqa.gov.zm",
    "caa.co.zm",
    "iba.org.zm",
    "zia.org.zm",
)

INTENT_CONTENT_TYPES = {
    "institution": frozenset({"institution"}),
    "programme": frozenset({"programme"}),
    "funding": frozenset({"funding"}),
    "career": frozenset({"career_profile"}),
    "skills": frozenset({"guidance", "regulation"}),
    "policy": frozenset({"policy", "guidance"}),
}

_FUNDING = re.compile(
    r"\b(scholarships?|bursar(?:y|ies)|loans?|helsb|tuition|fees?|deadlines?|intakes?)\b",
    re.IGNORECASE,
)
_PROGRAMME = re.compile(
    r"\b(requirements?|required|credits|marks?|eligib(?:le|ility)|entry|"
    r"undergraduate|what does it take|subject combination)\b",
    re.IGNORECASE,
)
_CAREER = re.compile(
    r"\b(?:what does a |work as |career:|job of )",
    re.IGNORECASE,
)
_SKILLS = re.compile(
    r"\b(teveta|tevet|vocational|trade)\b",
    re.IGNORECASE,
)
_POLICY = re.compile(
    r"\b(ecz|school certificate|statement of results?|grade 12 results?)\b",
    re.IGNORECASE,
)
_ABOUT = re.compile(
    r"\b(about|campuses?|where is|history)\b",
    re.IGNORECASE,
)

_MISMATCH_PENALTY = {
    ("institution", "career_profile"): 0.75,
    ("institution", "funding"): 0.35,
    ("programme", "career_profile"): 0.55,
    ("programme", "guidance"): 0.4,
    ("programme", "funding"): 2.0,
    ("programme", "institution"): 1.5,
    ("funding", "career_profile"): 0.45,
}


def parse_iso_date(raw: str) -> str:
    """Normalise a Last-researched or ISO date to YYYY-MM-DD, or empty."""
    text = (raw or "").strip()
    if not text:
        return ""
    if ISO_DATE.fullmatch(text):
        return text
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def parse_last_researched(markdown: str) -> str:
    """Read `Last researched: 11 September 2026` from a note."""
    match = LAST_RESEARCHED.search(markdown or "")
    if not match:
        return ""
    return parse_iso_date(match.group(1))


def parse_front_matter(block: str) -> dict:
    """Tiny YAML-ish `key: value` parser for optional Markdown front matter."""
    result: dict = {}
    for line in (block or "").splitlines():
        if ":" not in line or line.strip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip().strip('"').strip("'")
        if not key or not value:
            continue
        if key == "audience":
            inner = value.strip("[]")
            audience = tuple(
                part.strip().strip('"').strip("'")
                for part in inner.split(",")
                if part.strip().strip('"').strip("'")
            )
            if audience:
                result["audience"] = audience
        elif key in {
            "content_type",
            "source_authority",
            "last_verified",
            "review_due",
            "institution",
            "status",
        }:
            result[key] = value
    if "last_verified" in result:
        result["last_verified"] = parse_iso_date(result["last_verified"]) or result[
            "last_verified"
        ]
    return result


def extract_file_metadata(markdown: str) -> tuple[str, dict]:
    """Strip optional front matter and collect file-level dates/overrides."""
    text = markdown or ""
    meta: dict = {}
    match = FRONT_MATTER.match(text)
    if match:
        meta.update(parse_front_matter(match.group(1)))
        text = text[match.end() :]
    researched = parse_last_researched(text)
    if researched and not meta.get("last_verified"):
        meta["last_verified"] = researched
    return text, meta


def document_defaults(doc_id: str) -> dict:
    """Known-note defaults; unknown files stay generic guidance."""
    defaults = DOC_DEFAULTS.get(doc_id) or {}
    return {
        "content_type": defaults.get("content_type") or "guidance",
        "source_authority": defaults.get("source_authority") or "editorial",
        "last_verified": defaults.get("last_verified") or "",
        "institution": defaults.get("institution") or "",
        "audience": defaults.get("audience") or DEFAULT_AUDIENCE,
    }


def review_due_for(last_verified: str) -> str:
    parsed = parse_iso_date(last_verified)
    if not parsed:
        return ""
    start = date.fromisoformat(parsed)
    return (start + timedelta(days=REVIEW_WINDOW_DAYS)).isoformat()


def status_for(last_verified: str, today: date | None = None) -> str:
    """Stale only when a verification date is present and past review_due."""
    due = review_due_for(last_verified)
    if not due:
        return "active"
    current = today or date.today()
    return "needs_review" if current.isoformat() > due else "active"


def authority_from_source(source: str, fallback: str = "editorial") -> str:
    """Map a citation URL host to official / regulator / institution."""
    raw = (source or "").strip()
    host = ""
    if raw.lower().startswith("http"):
        host = urlparse(raw).netloc.lower().removeprefix("www.")
    blob = host or raw.lower()
    if any(marker in blob for marker in REGULATOR_MARKERS):
        return "regulator"
    if ".gov.zm" in blob:
        return "official"
    if any(marker in blob for marker in (".ac.zm", ".edu.zm", "unza.zm")):
        return "institution"
    return fallback if fallback in SOURCE_AUTHORITIES else "editorial"


def content_type_from_title(title: str) -> str:
    """Heading-level type when a file mixes about/fees/requirements sections."""
    heading = (title or "").strip().lower()
    if heading.startswith("career:") or heading.startswith("career descriptions"):
        return "career_profile"
    if heading.startswith("about ") or heading.startswith("about the "):
        return "institution"
    if "campus" in heading:
        return "institution"
    if any(
        word in heading
        for word in (
            "loan",
            "scholarship",
            "bursary",
            "tuition",
            "fee",
            "deadline",
            "intake",
            "helsb",
        )
    ):
        return "funding"
    if any(
        word in heading
        for word in ("credit", "requirement", "eligib", "what it takes", "entry")
    ):
        return "programme"
    return ""


@lru_cache(maxsize=1)
def institution_alias_pairs() -> tuple[tuple[str, str], ...]:
    """Longest-first (alias, slug) pairs from rankings JSON plus extras."""
    pairs: list[tuple[str, str]] = list(EXTRA_INSTITUTION_ALIASES)
    try:
        from .university_data import load_universities

        for uni in load_universities():
            short = str(uni.get("short_name") or "").strip()
            name = str(uni.get("name") or "").strip()
            slug = (short or name).lower()
            if not slug:
                continue
            if short:
                pairs.append((short.lower(), slug))
            if name:
                pairs.append((name.lower(), slug))
            stripped = name.lower().replace(" university", "").strip()
            if stripped and stripped not in {"the", "of"}:
                pairs.append((stripped, slug))
    except Exception:
        pass
    unique: dict[str, str] = {}
    for alias, slug in pairs:
        alias = alias.strip().lower()
        if len(alias) < 3:
            continue
        unique.setdefault(alias, slug)
    return tuple(sorted(unique.items(), key=lambda item: len(item[0]), reverse=True))


def infer_institution(title: str, text: str = "") -> str:
    """First institution mentioned in the heading, else the body prefix."""
    return _first_institution(title) or _first_institution((text or "")[:500])


def _first_institution(blob: str) -> str:
    text = (blob or "").lower()
    if not text:
        return ""
    for alias, slug in institution_alias_pairs():
        if re.search(rf"\b{re.escape(alias)}\b", text):
            return slug
    return ""


def classify_intent(question: str) -> str:
    """Map a student question to the content_type family we should prefer."""
    query = question or ""
    if _FUNDING.search(query):
        return "funding"
    if _PROGRAMME.search(query):
        return "programme"
    if _SKILLS.search(query):
        return "skills"
    if _CAREER.search(query):
        return "career"
    if _POLICY.search(query):
        return "policy"
    if _ABOUT.search(query) or infer_institution(query):
        return "institution"
    return ""


def chunk_fields(
    *,
    doc_id: str,
    title: str,
    source: str,
    text: str,
    file_meta: dict | None = None,
) -> dict:
    """Resolved metadata dict for a CorpusChunk (no dataclass import)."""
    defaults = document_defaults(doc_id)
    meta = {**defaults, **(file_meta or {})}
    title_type = content_type_from_title(title)
    yaml_type = str(meta.get("content_type") or "")
    content_type = title_type or (
        yaml_type if yaml_type in CONTENT_TYPES else defaults["content_type"]
    )
    yaml_authority = str(meta.get("source_authority") or "")
    fallback_authority = (
        yaml_authority
        if yaml_authority in SOURCE_AUTHORITIES
        else defaults["source_authority"]
    )
    source_authority = authority_from_source(source, fallback_authority)
    institution = str(meta.get("institution") or "") or infer_institution(title, text)
    last_verified = parse_iso_date(str(meta.get("last_verified") or ""))
    audience = meta.get("audience") or DEFAULT_AUDIENCE
    if isinstance(audience, str):
        audience = tuple(
            part.strip() for part in audience.split(",") if part.strip()
        ) or DEFAULT_AUDIENCE
    else:
        audience = tuple(str(item) for item in audience if item) or DEFAULT_AUDIENCE
    review_due = str(meta.get("review_due") or "") or review_due_for(last_verified)
    status = str(meta.get("status") or "") or status_for(last_verified)
    if status not in {"active", "superseded", "needs_review", "withdrawn"}:
        status = status_for(last_verified)
    return {
        "content_type": content_type if content_type in CONTENT_TYPES else "guidance",
        "source_authority": source_authority,
        "last_verified": last_verified,
        "review_due": review_due,
        "institution": institution,
        "audience": audience,
        "status": status,
    }


def metadata_score_boost(question: str, chunk) -> float:
    """Lift type/institution matches; drop career profiles on about-university asks."""
    intent = classify_intent(question)
    content_type = getattr(chunk, "content_type", "") or ""
    institution = getattr(chunk, "institution", "") or ""
    boost = 0.0
    if intent:
        wanted = INTENT_CONTENT_TYPES.get(intent, frozenset())
        if content_type in wanted:
            boost += 0.85
        else:
            boost -= _MISMATCH_PENALTY.get((intent, content_type), 0.0)
    query_institution = infer_institution(question)
    if query_institution and institution == query_institution:
        # Named-university questions must beat long shared programme tables
        # (Computer Science / Medicine appear in many eligibility chunks).
        boost += 2.5
    elif query_institution and institution and institution != query_institution:
        boost -= 1.0
    elif intent == "programme" and not query_institution:
        # "marks to go to college" should hit the general Credit floor, not one
        # university table or a TEVETA college list.
        if content_type == "programme" and not institution:
            boost += 4.0
        elif institution:
            boost -= 1.5
    return boost


def chroma_metadata(chunk) -> dict:
    """Chroma only stores str/int/float/bool metadata values."""
    audience = getattr(chunk, "audience", ()) or ()
    return {
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "source": chunk.source or "",
        "content_type": getattr(chunk, "content_type", "") or "guidance",
        "source_authority": getattr(chunk, "source_authority", "") or "editorial",
        "last_verified": getattr(chunk, "last_verified", "") or "",
        "review_due": getattr(chunk, "review_due", "") or "",
        "institution": getattr(chunk, "institution", "") or "",
        "audience": ",".join(audience),
        "status": getattr(chunk, "status", "") or "active",
    }


def serialize_chunk(chunk) -> dict:
    """JSON-friendly chunk record for rag_index.json."""
    audience = getattr(chunk, "audience", ()) or ()
    return {
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "source": chunk.source,
        "text": chunk.text,
        "content_type": getattr(chunk, "content_type", "") or "guidance",
        "source_authority": getattr(chunk, "source_authority", "") or "editorial",
        "last_verified": getattr(chunk, "last_verified", "") or "",
        "review_due": getattr(chunk, "review_due", "") or "",
        "institution": getattr(chunk, "institution", "") or "",
        "audience": list(audience),
        "status": getattr(chunk, "status", "") or "active",
    }


def stored_metadata_fields(metadata: dict | None) -> dict:
    """Rebuild chunk metadata from Chroma or rag_index records."""
    meta = metadata or {}
    audience_raw = meta.get("audience") or "grade_12"
    if isinstance(audience_raw, (list, tuple)):
        audience = tuple(str(item) for item in audience_raw if item)
    else:
        audience = tuple(
            part.strip() for part in str(audience_raw).split(",") if part.strip()
        )
    return {
        "content_type": str(meta.get("content_type") or "guidance"),
        "source_authority": str(meta.get("source_authority") or "editorial"),
        "last_verified": str(meta.get("last_verified") or ""),
        "review_due": str(meta.get("review_due") or ""),
        "institution": str(meta.get("institution") or ""),
        "audience": audience or DEFAULT_AUDIENCE,
        "status": str(meta.get("status") or "active"),
    }
