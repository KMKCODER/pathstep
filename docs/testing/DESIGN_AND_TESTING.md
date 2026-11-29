# Design and Testing Document

**PathStep**  
**Author:** Kapembwa Kangali  
**Repository:** https://github.com/KMKCODER/smart_career_guide  
**Status:** Complete - Sprint 3 measured results  
**Doc update:** living UML and frontend smoke mapped to live screens

**Related design artifacts**

| Artifact | Location |
|----------|----------|
| UML, context, class, ER, use-case, sequence | [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md) |
| Interest-chip matching | [Interest-chips.md](../architecture/Interest-chips.md) |
| Requirements | [SRS.md](../srs/SRS.md) |

---

## 1. Introduction

PathStep is a hybrid AI web application for Zambian Grade 12 students. It combines:

1. **OCR + grade parsing** - Extract results from uploaded slips  
2. **Rule-based matching** - Deterministic scoring against `zambian_careers.json`  
3. **RAG chat** - Document-grounded answers with citations for follow-up questions  

The rule engine is the **source of truth for eligibility**; RAG explains, supplements, and answers open-ended questions without overriding structured matches.

---

## 2. System Context Diagram

The living context, class, ER, use-case, and sequence diagrams are in [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md). The sketch below is the same boundary used for test planning.

```text
                    +-------------------+
                    |  Grade 12 Student |
                    +---------+---------+
                              |
                    Upload / Ask / Manual Entry
                              |
                    +---------v---------+
                    | PathStep |
                    +---------+---------+
                              |
          +-------------------+-------------------+
          |                   |                   |
    zambian_careers.json   OCR Engine        RAG Documents
          |                   |                   |
          +-------------------+-------------------+
                              |
                    +---------v---------+
                    | OpenAI API        |
                    | (optional rewrite)|
                    +-------------------+
```

**External actors:** students, teachers/counselors, guardians.  
**External systems:** OpenAI is optional (chat rewrite only). Matching, OCR parsing, extractive RAG, and Chroma hashed embeddings work without a key. No live university or HELSB APIs in v1.

---

## 3. Component Architecture

```text
Browser (Bootstrap 5)
        |
        v
Django Views / REST API
        |
        v
Services Layer
  ├── OCRService                   - Tesseract, pypdf, Pillow, grade parser
  ├── grade_rules / ecz_points     - sitting checks and best-six points
  ├── CareerRecommendationEngine   - JSON scoring, interest chips
  ├── HELSBEligibilityChecker      - advisory loan readiness
  ├── RAGService                   - lexical retrieve, extractive answer, optional rewrite
  └── report_service               - text-only match PDF
        |
        v
Data Layer
  ├── SQLite                       - sessions, chat history, OCR metadata
  ├── zambian_careers.json
  ├── zambian_universities.json
  └── ChromaDB (optional hashed embeddings)
        |
        v
OpenAI API (optional rewrite; CI never calls it)
```

### Sequence: Upload → Match → Chat

Matching is always `POST /api/manual-entry` after the student reviews grades. Upload does not score careers.

```mermaid
sequenceDiagram
    actor Student
    participant UI as Browser
    participant API as Django views
    participant OCR as OCRService
    participant Rules as grade_rules
    participant Engine as CareerRecommendationEngine
    participant RAG as RAGService
    participant Store as SQLite
    participant Notes as Corpus / Chroma

    Student->>UI: Upload results slip
    UI->>API: POST /api/upload
    API->>OCR: validate_file + extract_from_file
    OCR-->>API: subject-grade pairs
    API-->>UI: grades for review on Manual tab

    Student->>UI: Confirm grades + optional interests
    UI->>API: POST /api/manual-entry
    API->>Rules: validate_matching_grades
    API->>Engine: recommend(grades, interests)
    Engine-->>API: ranked matches + strength
    API-->>UI: matches + ecz_summary
    API->>Store: ensure UserSession

    Student->>UI: Ask a follow-up
    UI->>API: POST /api/chat
    API->>Store: recent ChatHistory
    API->>RAG: chat(question, grades, matches, history)
    RAG->>Notes: retrieve chunks
    Notes-->>RAG: cited passages
    Note over RAG: Extractive answer; OpenAI rewrite only if configured
    RAG-->>API: answer + citations
    API->>Store: persist user and assistant turns
    API-->>UI: cited reply
```

---

## 4. Technology Choices

| Component | Choice | Reason |
|-----------|--------|--------|
| Web framework | Django 5.x | Single deploy for API + templates; CSRF built-in |
| OCR | Tesseract + Pillow | Open-source; grayscale/contrast without OpenCV |
| Career data | `zambian_careers.json` (30+ careers) | Auditable, version-controlled eligibility rules |
| Session store | SQLite | Lightweight; session-scoped chat history |
| Vector store | ChromaDB (embedded, optional) | No extra hosted cost; lexical retrieval always available |
| LLM | Optional OpenAI gpt-4o-mini | Extractive answers work without a key; rewrite is optional |
| Embeddings | Hashed bag-of-words in `PathStepEmbeddingFunction` | No model download; CI stays offline |
| CI/CD | GitHub Actions | Ruff + pytest + `--cov-fail-under=80` |
| Hosting | Render | Free tier; HTTPS |

---

## 5. Design Patterns

| Pattern | Application |
|---------|-------------|
| Layered architecture | Templates → Views → Services → Data |
| Service layer | Isolated OCR, matching, RAG logic |
| Hybrid orchestration | Match results injected into RAG system prompt |
| RAG pipeline | Ingest → chunk → retrieve (lexical + optional Chroma) → extractive answer → optional LLM rewrite |
| Repository pattern | JSON loader for careers; Chroma wrapper for documents |

---

## 6. Data Model

### 6.1 Career schema (`zambian_careers.json`)

```json
{
  "career": "Medical Doctor",
  "career_field": "Health",
  "description": "Diagnose and treat patients in clinical settings.",
  "required_subjects": {
    "English": "4",
    "Biology": "2",
    "Chemistry": "2",
    "Mathematics": "4"
  },
  "subjects_required": ["Biology", "Chemistry", "English", "Mathematics"],
  "interests": ["Helping people", "Health", "Science"],
  "institutions": ["UNZA", "Levy Mwanawasa Medical University"],
  "minimum_grade": "5 Credits including English, Biology, and Chemistry at grade 6 or better",
  "scholarships": ["Government Bursary", "HELSB"],
  "helsb_eligible": true,
  "salary_range_zmw": "K6,000 – K15,000 / month"
}
```

**Matching logic:** For each career, compare student grade per required subject against the threshold (lower ECZ grade = better). Score is requirement coverage plus small hardness, quality, and specificity tie-breakers. Interest chips add a capped bonus; they cannot invent eligibility.

### 6.2 SQLite ER diagram

Mermaid ER is in [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md). Session tables are best-effort; matching, OCR, and chat still return if the database is unavailable.

```text
UserSession                    OCRUpload
├── session_id (PK)            ├── id (PK)
├── created_at                 ├── session_id (FK)
└── updated_at                 ├── filename
                               ├── parsed_text
ChatHistory                    ├── grades_json
├── id (PK)                    └── created_at
├── session_id (FK)
├── role
├── message
├── citations_json
└── timestamp

CareerResult
├── id (PK)
├── session_id (FK)
├── career
├── score
├── institution
└── created_at
```

### 6.3 RAG document corpus

Fifteen Markdown guidance files in `data/documents/` (ingested as heading-section chunks), plus career descriptions ingested from `data/zambian_careers.json`. Anonymized upload demos live in `docs/sample_ecz_results/`.

| File | Role | Size |
|------|------|------|
| `zambian_undergraduate_eligibility_corpus.md` | Programme Credits / sitting notes by university | 15.6 KB |
| `what-it-takes-to-study.md` | “What it takes” tables (UNZA, LMMU, and others) | 12.4 KB |
| `about-zambian-universities.md` | About profiles for the sixteen ranked universities | 12 KB |
| `campuses-fees-intakes-deadlines.md` | Campuses, HELSB loan dates, no live fee/cut-off table | - |
| `more-zambian-universities.md` | Unicaf, ZAOU, Eden, Palabana, ZUT, and others | - |
| `teveta-colleges-and-skills.md` | What TEVET is, TEVETA, levels, MoTS colleges, TEVET bursary | - |
| `aviation-training-zambia.md` | CAA, ZASTI flying/engineering/ATM, ZACL airports, work settings | - |
| `architecture-training-zambia.md` | Architecture routes, ZIA, UNZA/CBU-style programmes | - |
| `journalism-training-zambia.md` | UNZA/ZAMCOM/Mulungushi journalism routes, IBA, newsroom workplaces | - |
| `scholarships-and-funding.md` | HELSB loans vs named bilateral scholarship calls | - |
| `helsb-student-loans.md` | HELSB loan meaning, 2026/2027 eligibility, documents, support levels, repayment | - |
| `ecz-grade-12-results.md` | ECZ Grade 12 sitting and next steps | 1.5 KB |
| `unza-admissions.md` | UNZA admissions overview | 1.4 KB |
| `after-grade-12-next-steps.md` | Post-results pathways including TEVET | - |
| `public-universities.md` | Public university overview | - |

Ingest: `python scripts/ingest_documents.py`. Retrieval is lexical over these files, with optional Chroma when embeddings are configured. Each chunk stores `content_type`, `source_authority`, `last_verified`, `review_due`, `institution`, `audience`, and `status` (inferred from the file, heading, source URL, and `Last researched` line). Ranking boosts matching type and institution; citations expose `last_verified` in chat.

---

## 7. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Availability | 99% uptime |
| Career matching latency | ≤3 sec |
| OCR latency | ≤5 sec |
| Chat latency | ≤7 sec |
| Concurrent users | 200 (free tier) |
| Unit test coverage (core services) | ≥80% |
| Accessibility | WCAG 2.1 AA where practicable |

---

## 8. Deployment Architecture

```mermaid
flowchart TB
    GH[GitHub] --> GHA[GitHub Actions]
    GHA --> Docker[Docker Build]
    Docker --> Render[Render / Railway]
    Render --> Django[Django + Tesseract]
    Django --> SQLite[(SQLite)]
    Django --> Chroma[(ChromaDB)]
    Django --> OpenAI[OpenAI API optional]
```

### Cost analysis

| Item | Cost |
|------|------|
| Render / Railway | Free tier |
| GitHub + Actions | Free |
| ChromaDB + SQLite | Free |
| OpenAI embeddings | ~$5 |
| OpenAI chat (testing + demo) | ~$10 |
| **Total estimate** | **<$20** |

**On-premises comparison:** Would require dedicated server, OS patching, and Tesseract installation; higher ops burden for no benefit. Cloud free tier selected.

---

## 9. Security & Threat Model

| Threat | Mitigation | Status |
|--------|------------|--------|
| SQL injection | Django ORM | Implemented |
| Prompt injection | Domain-scoped system prompt; 500-char question cap; out-of-domain refusal; no tool execution from chat | Implemented |
| File upload attacks | Type/size validation; temp storage; delete after OCR | Implemented |
| Malicious PDFs | Safe parsing (`pypdf`); reject corrupt files | Implemented |
| API abuse | No dedicated rate limiter on free-tier Render (residual gap) | Not implemented |
| XSS | Django auto-escape; chat Markdown render is constrained | Implemented |
| CSRF | Django middleware on cookie forms; JSON APIs are `csrf_exempt` with payload checks | Implemented |
| Secret leakage | `.env` + GitHub Secrets; pytest never calls the live LLM | Implemented |

---

## 10. Ethical Considerations

- Recommendations are **advisory** - not admission decisions.  
- Students must **verify** with official institutions and ECZ.  
- **Transparent rules** - eligibility logic documented in JSON schema.  
- **Citations required** - RAG answers show sources when available.  
- **Data minimization** - uploads deleted post-processing; session-scoped history.  
- **No demographic profiling** - matching uses grades and stated interests only.

---

## 11. Testing Strategy

Automated tests were chosen for matching, grade rules, HELSB, and RAG contract checks because those paths must stay **deterministic** in CI. Live OpenAI calls are skipped (`PYTEST_CURRENT_TEST`); extractive RAG plus mocked generation keep the suite free and stable. Labeled evaluation sets sit beside pytest so Sprint 3 metrics can be re-run with:

```bash
ruff check career_guidance career_guidance_project scripts manage.py
pytest --cov=career_guidance/services --cov-fail-under=80
python scripts/run_matching_eval.py
python scripts/run_ocr_eval.py
python scripts/run_rag_eval.py
```

GitHub Actions on `main` (`.github/workflows/ci.yml`) runs Ruff and the coverage-gated pytest job. The coverage gate is **80% on `career_guidance/services`**.

| Suite | File | What it proves |
|-------|------|----------------|
| Service units | `career_guidance/tests/test_services.py` | OCR, grade rules, engine, HELSB, ECZ points, report PDF, RAG contracts |
| API integration | `career_guidance/tests/test_views.py` | JSON endpoints, health, policies, session chat restore |
| UI smoke + flows | `career_guidance/tests/test_frontend.py` | Wireframe screens render; browser-shaped API flows |
| Eval harnesses | `career_guidance/tests/test_eval_harnesses.py` | Labeled-set shape and Sprint 3 metric floors |
| RAG labeled set | `career_guidance/tests/test_rag_eval.py` | 30 unique questions; citation and guardrail checks |

### 11.1 Unit tests

| Component | Test cases |
|-----------|------------|
| Grade parser / OCR | Numeric and ONE–NINE rows, aliases, noise lines, file validation, Pillow preprocess |
| Grade rules | School Certificate vs GCE sitting; English required; too few subjects |
| CareerRecommendationEngine | Medicine / Engineering / Business tracks; aliases; interest chips; empty grades |
| HELSB / ECZ / report | Likely vs blocked profiles; best-six points; PDF bytes without images |
| University data | Rank list + source citations from `zambian_universities.json` |
| RAGService | Corpus retrieval, citations, greetings, about-PathStep, guardian prompt, session history in the prompt |
| Eval harnesses | Matching Top-5 / P@5; OCR accuracy / CER; 30-question RAG set |

### 11.2 Integration tests

| Endpoint | Scenario |
|----------|----------|
| `GET /health` and `GET /api/health` | `status`, corpus, chroma, `llm_configured` |
| `GET /api/careers` | At least 30 careers |
| `GET /api/universities` | Rank rows and source disclaimer |
| `POST /api/upload` | Unsupported extension rejected |
| `POST /api/manual-entry` | Valid/invalid payloads; GCE rejection; interest boost |
| `POST /api/helsb-check` | Likely vs not-likely (non-citizen) |
| `POST /api/chat` | Citations, unknown/out-of-domain, greeting, about-PathStep, oversized question |
| `GET /api/chat` | Session history persist + restore |
| `POST /api/report` | Requires matches; returns PDF |
| `GET /` `/helsb` `/privacy` `/terms` `/disclaimer` | Pages load; footer policy links |

### 11.3 UI smoke

Frontend pytest (`test_frontend.py`) checks that live screens still render and that the browser-shaped APIs return the fields the UI binds.

| Screen | Automated evidence |
|--------|-------------------|
| Landing `/` | `TestFrontendPage.test_index_*` - brand, Get started / Matches / Rankings / HELSB, Ask PathStep |
| Manual entry `/#get-started` | `#manual-form`, subject chips, grade picks, interest chips; `TestFrontendFlows.test_manual_entry_flow_medicine_track` |
| Upload slip `/#get-started` | `#upload-form`, dropzone, max 5 MB; `test_upload_rejects_unsupported_extension` |
| Matches `/#results-section` | Snapshot, ranked list, empty state, clear, download PDF; flow asserts `strength`, salary, HELSB, university websites, `ecz_summary` |
| Chat `/#chat-section` | FAQ cards, `#chat-panel`, composer, print/clear; `test_chat_flow_after_matching` |
| Rankings `/#rankings` | Table and uniRank / EduRank citations; `test_universities_list` |
| HELSB `/helsb` | Criteria, checker form, official portal link; `test_helsb_check_*` |

`TestFrontendFlows` posts the same JSON the static `app.js` client builds (grades, then chat with those matches). It is not a browser driver.

### 11.4 Manual / exploratory

Walk a desktop and a narrow viewport:

- Landing → manual entry: enter six subjects including English, optional Health chip, submit.  
- Upload: drop a slip from `docs/sample_ecz_results/` or a clear JPG; confirm extracted grades before matching. Photo OCR on real camera slips is **not** in the labeled set.  
- Matches: strength labels, subject bars, university links, Download PDF report.  
- Chat: FAQ card send, a follow-up in the same session, citations visible.  
- Rankings / HELSB: rankings disclaimer; likely vs blocked answers; policy footer.

### 11.5 Evaluation metrics *(Sprint 3 actuals)*

Runs are local extractive RAG (no live LLM). Scripts write JSON under `data/evaluation/`.

**OCR** - 12 synthetic transcripts / ECZ-style word-grade rows (`ocr_eval_set.json`). Not camera photos.

| Metric | Target | Actual |
|--------|--------|--------|
| Grade extraction accuracy | ≥95% | **100%** |
| CER | ≤5% | **0%** |
| Mean processing time | ≤5 sec | **3.0 ms** |

**Career matching** - 12 labeled grade profiles (`matching_eval_set.json`).

| Metric | Target | Actual |
|--------|--------|--------|
| Top-5 accuracy (labeled set) | ≥90% | **100%** |
| Precision@5 | ≥80% | **96.7%** |
| Sample tracks pass (Med/Eng/Bus) | 3/3 | **3/3** |
| Mean matching latency | ≤3 sec | **14 ms** |

**RAG** - 30 labeled questions (`rag_eval_set.json`).

| Metric | Target | Actual |
|--------|--------|--------|
| Citation accuracy (n=30) | ≥95% | **100%** |
| Unsupported when docs exist | <5% | **0%** (retrieval hit rate 100%) |
| Contradicts rule engine | <5% | **0%** (guardrail pass rate 100%) |
| Mean `/api/chat` latency | ≤7 sec | **p50 58 ms / p95 131 ms** (local) |

---

## 12. Test Results Summary

Sprint 3 quality evidence:

- **Coverage:** **90%** on `career_guidance/services` (141 passed, 2 skipped). Gate is `--cov-fail-under=80` in `.github/workflows/ci.yml`.
- **CI:** Ruff + pytest on every PR to `main`. LLM is never called from pytest.
- **UI:** Frontend smoke asserts landing, entry, matches, chat, rankings, and HELSB landmarks; flows cover medicine-track matching and cited chat after matches.
- **Known limitations:**
  - OCR **photo** accuracy was not measured; the 100% / 0% CER figures are parser tests on synthetic text. Low-resolution camera slips remain a risk - manual entry is the fallback.
  - RAG quality depends on the curated Markdown corpus plus career JSON chunks; thin or expired topics still return “I don’t know” or “check the current advert”.
  - Chat/upload **rate limiting is not implemented** on the free-tier host.
  - Free-tier Render cold starts may exceed latency targets on first request after idle.
  - Production chat latency with a live OpenAI rewrite was not re-measured in this pass.
  - Visual layout is not covered by pytest; regressions need a manual pass or a future browser suite.  

---

## 13. Future Improvements

- Reinforcement learning from user feedback on match quality  
- Predictive admission probability models  
- Integration with university admission APIs  
- Holland Codes (RIASEC) personality matching  
- Mobile app (Flutter / React Native)  
- Multilingual support: English, Bemba, Nyanja, Tonga, Lozi  
- Offline-first mode for low-connectivity schools  
- Expanded scholarship ingestion pipeline  
- Browser-driven visual tests for landing, entry, matches, chat, rankings, and HELSB  

---

## 14. References

- [PROJECT_PLAN.md](../project-mgt/PROJECT_PLAN.md) - sprint plan, backlog, acceptance criteria  
- [README.md](../../README.md) - setup and API overview  
- [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md) - context, layered architecture, class, ER, use-case, sequence, and deployment diagrams  
- [Interest-chips.md](../architecture/Interest-chips.md) - interest matching rules  
- [SRS.md](../srs/SRS.md) - requirements and verification methods  
