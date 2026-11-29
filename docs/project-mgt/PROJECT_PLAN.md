# PathStep - Project Plan

**Program:** Master of Science in Software Engineering (MSSE)  
**Project type:** AI system - hybrid OCR + rule-based career matching + RAG chat  
**Duration:** ~3.5 months  
**Team size:** 2 members  
**Repository:** [smart_career_guide](https://github.com/KMKCODER/smart_career_guide)

**Team**

| Member | Roles |
|--------|-------|
| **Kapembwa Kangali** | Product Owner, Scrum Master, Backend Engineer, Frontend Engineer, DevOps, QA, Code Owner |

---

## 1. Project Summary

### Problem Statement

Grade 12 learners in Zambia often lack structured, personalized guidance when choosing careers, university programs, scholarships, and skills training paths. Information is scattered across institutions, brochures, and informal advice, making it difficult for students, teachers, and guardians to align exam results, subject choices, and interests with real national opportunities.

### Solution

**PathStep** is a hybrid AI web application for Zambian Grade 12 students. It combines three layers:

1. **Structured input** - Upload a Grade 12 results slip (OCR) or enter grades manually  
2. **Rule-based matching** - `CareerRecommendationEngine` scores grades against 30+ Zambian careers and institution requirements in `zambian_careers.json`  
3. **RAG chat** - Retrieval-augmented generation answers follow-up questions grounded in curated documents (university guides, scholarships, admission policies) with citations  

The rule engine provides **deterministic, testable recommendations**; RAG provides **natural-language explanations** and handles open-ended questions the JSON database cannot answer alone.

### Target Users

| Persona | Needs |
|---------|-------|
| **Grade 12 student** | Upload results, see matched careers, ask follow-up questions about scholarships and admissions |
| **Teacher / counselor** | Structured guidance tool to support learners at scale |
| **Guardian / parent** | Clear, trustworthy information to support decision-making |

### Success Criteria

- Working deployed web application accessible via public URL
- OCR and manual entry produce accurate career matches from `zambian_careers.json`
- RAG chat returns citation-backed answers; does not contradict rule-engine matches
- Non-functional targets met (see below) or documented with justification
- All deliverables submitted (repo, task board, design/testing doc, demo video)
- Score of 4+ on project and presentation rubrics

### Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| **Availability** | 99% uptime on deployed version |
| **Performance - matching** | Career recommendations generated within 3 seconds |
| **Performance - OCR** | Average image processed in under 5 seconds |
| **Performance - chat** | RAG response in under 7 seconds |
| **Scalability** | Support 200 concurrent users on free-tier hosting |
| **Security** | HTTPS, CSRF protection, upload validation, rate limiting |
| **Accessibility** | WCAG 2.1 AA where practicable (forms, contrast, labels) |
| **Maintainability** | Modular services with ≥80% unit test coverage on core services |

---

## 2. System Design

### 2.1 System Context Diagram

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
    (30+ careers)          (Tesseract)       (PDFs / Markdown)
          |                   |                   |
          +-------------------+-------------------+
                              |
                    +---------v---------+
                    |    OpenAI API     |
                    | (embeddings + LLM)|
                    +-------------------+
```

External actors: **students**, **teachers/counselors**, **guardians**. The system reads structured career data and document corpora; it does not write to external institution systems.

### 2.2 Architecture Overview (Data Flow)

```mermaid
flowchart TB
    subgraph Input
        A[Upload results slip]
        B[Manual grade entry]
        C[Chat / questions]
    end

    subgraph Core["Structured layer (Django)"]
        D[Tesseract OCR + grade parser]
        E[CareerRecommendationEngine]
        F[zambian_careers.json]
    end

    subgraph RAG["AI layer"]
        G[Document store: PDFs / Markdown]
        H[ChromaDB + embeddings]
        I[LLM with retrieved context]
    end

    A --> D --> E
    B --> E
    F --> E
    E --> J[Matched careers + institutions]
    C --> I
    J --> I
    G --> H --> I
    I --> K[Personalized answers with citations]
```

### 2.3 Component Diagram

```text
Browser (Bootstrap 5 UI)
        |
        v
Django Views / REST API
        |
        v
Services Layer
  ├── OCRService
  ├── CareerRecommendationEngine
  └── RAGService
        |
        v
Data Layer
  ├── SQLite (sessions, chat history, uploads metadata)
  ├── zambian_careers.json
  └── ChromaDB (vector embeddings)
        |
        v
OpenAI API (embeddings + chat completion)
```

### 2.4 Sequence Diagram - Upload to RAG Chat

```mermaid
sequenceDiagram
    actor Student
    participant UI as Browser UI
    participant API as Django API
    participant OCR as OCRService
    participant Engine as CareerRecommendationEngine
    participant RAG as RAGService
    participant DB as ChromaDB
    participant LLM as OpenAI API

    Student->>UI: Upload results slip
    UI->>API: POST /api/upload
    API->>OCR: Extract text + parse grades
    OCR-->>API: Subject–grade pairs
    API->>Engine: Score careers
    Engine-->>API: Top matches + institutions
    API-->>UI: Display matches (user confirms grades)

    Student->>UI: Ask follow-up question
    UI->>API: POST /api/chat
    API->>RAG: Query + grades + match context
    RAG->>DB: Retrieve relevant chunks
    DB-->>RAG: Document passages
    RAG->>LLM: Prompt with context
    LLM-->>RAG: Generated answer
    RAG-->>API: Answer + citations
    API-->>UI: Render cited response
```

### 2.5 Deployment Architecture

```mermaid
flowchart TB
    Dev[Developers] --> GH[GitHub Repository]
    GH --> GHA[GitHub Actions]
    GHA -->|PR| Test[Lint + pytest]
    GHA -->|merge main| Docker[Docker Build]
    Docker --> Render[Render / Railway]
    Render --> Django[Django App]
    Django --> SQLite[(SQLite)]
    Django --> Chroma[(ChromaDB)]
    Django --> OpenAI[OpenAI API]
```

---

## 3. Team Structure & Roles

| Role | Responsibilities | Member |
|------|------------------|--------|
| **Product Owner** | Owns vision, writes/prioritizes user stories, accepts sprint deliverables, defines Zambian education domain content scope | Kapembwa Kangali |
| **Scrum Master** | Facilitates ceremonies, removes blockers, maintains sprint board, tracks velocity | Kapembwa Kangali |
| **Backend / AI Engineer** | Django API, OCR/parser, `CareerRecommendationEngine`, RAG pipeline, document ingestion | Kapembwa Kangali |
| **Frontend Engineer** | Bootstrap UI - upload form, grade entry, results view, chat panel | Kapembwa Kangali |
| **DevOps / QA** | CI/CD, deployment, automated testing, monitoring, regression testing | Kapembwa Kangali |
| **Code Owner** | Review and approve pull requests, enforce coding standards and branch protection | Kapembwa Kangali |

**Work split (typical):**

- **Kapembwa:** product backlog, sprint facilitation, Django services, OCR/matching engine, RAG pipeline, prompt engineering, career JSON and document curation, Bootstrap templates/static assets, chat UI, GitHub Actions, deployment (Render/Railway), test suites, design/testing doc, sprint demo recording

The Code Owner reviews and approves pull requests before merge to `main`.

**Ceremonies (weekly):**

- Sprint planning (start of each sprint, all members)
- Weekly standup (~30 min, time-boxed)
- Sprint review demo to Product Owner (end of each sprint)
- Sprint retrospective (end of each sprint)

---

## 4. Technology Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Backend** | Python Django 5.x | Mature web framework; serves templates and REST API in one deploy |
| **Frontend** | HTML5, CSS3, JavaScript, Bootstrap 5 | Responsive UI; no separate SPA build step for a 2-person team |
| **OCR** | Tesseract + `pytesseract` + Pillow; digital PDFs via `pypdf` | Extract grades from photos and text-based ECZ slips (no OpenCV) |
| **Career data** | `data/zambian_careers.json` + SQLite | Structured source of truth for matching (30+ careers, 15+ institutions) |
| **RAG / AI** | Lexical retrieve + extractive answer; optional OpenAI rewrite | AI-system requirement; chat works without a key |
| **Vector store** | ChromaDB (embedded, optional) | Lexical search always on; no extra hosted DB cost |
| **Embeddings** | Hashed bag-of-words in `PathStepEmbeddingFunction` | No model download; CI stays offline |
| **Source control** | GitHub | Required |
| **CI/CD** | GitHub Actions | Automated test + deploy on merge to `main` |
| **Hosting** | Render or Railway (free tier) | Requirement for deployed web app |
| **Task board** | Trello (Scrum board) | Required deliverable; link in README |

### Architectural Patterns

- **Layered architecture:** Templates/Static → Views → Services → Data  
- **Service layer:** `OCRService`, `CareerRecommendationEngine`, `HELSBEligibilityChecker`, `RAGService`  
- **Hybrid orchestration:** Rule-engine output injected into RAG prompt context  
- **RAG pipeline pattern:** Ingest → Chunk → Retrieve (lexical + optional Chroma) → extractive answer → optional LLM rewrite  
- **Repository pattern:** JSON career store; vector store for documents  
- **REST API:** JSON endpoints for upload, manual entry, careers, chat  

### API Endpoints (Target)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check (`status`, `rag` readiness). Also `/health` |
| `POST` | `/api/upload` | Upload results image or PDF for OCR / text extract |
| `POST` | `/api/manual-entry` | Submit grades (+ optional interests); returns matches and `ecz_summary` |
| `GET` | `/api/careers` | Retrieve full career database |
| `GET` | `/api/subjects` | Retrieve supported subject list |
| `GET` | `/api/universities` | Rankings + source citations |
| `POST` | `/api/helsb-check` | Advisory HELSB loan readiness |
| `POST` | `/api/report` | Download a career-match PDF |
| `GET` / `POST` | `/api/chat` | Restore session history / RAG chat |

---

## 5. Data Model

### 5.1 Career Database Schema (`zambian_careers.json`)

Each career entry follows this schema:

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
  "scholarships": ["Government Bursary", "HELB"]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `career` | string | Career title |
| `career_field` | string | Sector (Health, Engineering, Business, etc.) |
| `description` | string | Short career summary |
| `required_subjects` | object | Subject → maximum grade (lower is better in Zambian ECZ scale) |
| `subjects_required` | array | Required subject names for matching |
| `interests` | array | Tags for interest-based filtering |
| `institutions` | array | Zambian institutions offering related programs |
| `minimum_grade` | string | Human-readable entry requirement |
| `scholarships` | array | Known funding options (optional) |

### 5.2 SQLite ER Diagram (Session & Audit Data)

```text
UserSession                    OCRUpload
├── session_id (PK)            ├── id (PK)
├── created_at                 ├── session_id (FK)
└── updated_at                 ├── filename
                               ├── parsed_text
ChatHistory                    ├── grades_json
├── id (PK)                    └── created_at
├── session_id (FK)
├── role (user | assistant)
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

Structured career eligibility remains in JSON; SQLite stores session state, chat history, and OCR audit trail only.

---

## 6. Product Backlog (User Stories)

Stories are prioritized for sprint assignment. Story points (SP) are estimates.

### Epic A - Foundation & Infrastructure

| ID | User Story | Priority | SP |
|----|------------|----------|-----|
| US-A1 | As a developer, I want a GitHub repo with branch protection and CI so that code is tested automatically on every PR. | Must | 3 |
| US-A2 | As a developer, I want a documented local dev setup (Python, Tesseract, `.env.example`) so that any team member can run the app locally. | Must | 2 |
| US-A3 | As a team, we want a Trello board linked from the README so that all tasks and sprint progress are visible. | Must | 1 |

### Epic B - OCR & Career Matching (Structured Layer)

| ID | User Story | Priority | SP |
|----|------------|----------|-----|
| US-B1 | As a Grade 12 student, I want to upload a photo of my results slip so that my grades are extracted automatically. | Must | 8 |
| US-B2 | As a student, I want to enter my subject grades manually when I don't have a digital photo of my slip. | Must | 3 |
| US-B3 | As a student, I want to see careers matched to my grades with required subjects, institutions, and minimum entry criteria. | Must | 8 |
| US-B4 | As a student, I want to filter or rank matches by my stated interests (e.g., healthcare, engineering). | Should | 3 |

### Epic C - RAG Chat (AI Layer)

| ID | User Story | Priority | SP |
|----|------------|----------|-----|
| US-C1 | As a system admin, I want to ingest PDF/Markdown documents about Zambian universities and scholarships so that the knowledge base is searchable. | Must | 5 |
| US-C2 | As a student, I want to ask follow-up questions (e.g., scholarships at UNZA) and receive answers grounded in official documents. | Must | 8 |
| US-C3 | As a student, I want to see source citations with each chat answer so that I can verify the guidance. | Must | 3 |
| US-C4 | As a Product Owner, I want RAG responses to use my matched careers and grades as context and not contradict the rule engine. | Must | 5 |
| US-C5 | As a Product Owner, I want the RAG pipeline to handle "I don't know" gracefully when no relevant documents exist. | Should | 3 |

### Epic D - Web Application & UX

| ID | User Story | Priority | SP |
|----|------------|----------|-----|
| US-D1 | As a student, I want a responsive web interface (upload, manual entry, results, chat) on mobile and desktop. | Must | 5 |
| US-D2 | As a teacher, I want a landing page explaining what the app does and who it is for. | Must | 2 |
| US-D3 | As a user, I want session-based conversation history so that follow-up chat questions retain context. | Should | 5 |
| US-D4 | As a guardian, I want readable, jargon-free summaries of career options and next steps. | Could | 3 |

### Epic E - Quality, Deployment & Submission

| ID | User Story | Priority | SP |
|----|------------|----------|-----|
| US-E1 | As a developer, I want unit and integration tests for OCR parser, matching engine, and RAG API so that regressions are caught in CI. | Must | 8 |
| US-E2 | As a user, I want the app deployed to a public URL (Render/Railway) so that stakeholders can access it without local setup. | Must | 5 |
| US-E3 | As a grader, I want a design and testing document in the repo explaining architecture decisions and test coverage. | Must | 3 |
| US-E4 | As a team, we want a 15–20 minute demo video showing OCR, matching, and RAG chat on the deployed app. | Must | 2 |

### Acceptance Criteria (Must-have stories)

**US-B1 - Upload Grade 12 results slip**

- Given a valid image upload (JPG, PNG, PDF, TIFF, BMP), the system extracts all detectable subject–grade pairs.
- The user can review and edit extracted grades before matching runs.
- Invalid file types or oversize files are rejected with a clear error message.
- OCR processing completes within 5 seconds under normal conditions on the deployed environment.

**US-B2 - Manual grade entry**

- Given a completed form with valid ECZ grades (1–9), matching runs without upload.
- Missing required subjects (e.g., English) show validation errors before submission.
- Manual entry produces the same match output format as OCR flow.

**US-B3 - Career matching**

- Given confirmed grades, the engine returns at least one match when criteria are met.
- Each match shows career name, institutions, minimum entry text, and match score.
- Results are returned within 3 seconds.

**US-C2 - RAG follow-up chat**

- Given a student question and prior match context, the response cites at least one retrieved document when available.
- Response time is under 7 seconds on average.
- Answers do not state the student is eligible when the rule engine marked them ineligible.

**US-C3 - Citations**

- Every chat response includes document title and source reference where retrieval succeeded.
- Citations link to or name the ingested document chunk used.

**US-E1 - Automated tests**

- Unit test coverage ≥80% on `OCRService`, `CareerRecommendationEngine`, and `RAGService`.
- CI fails the PR if tests fail or coverage drops below threshold.

**US-E2 - Deployment**

- App is reachable via HTTPS public URL documented in README.
- Health endpoint returns 200 on production.

---

## 7. Evaluation Metrics

Measurable criteria for AI and system quality (results recorded in Sprint 3 design doc).

### OCR

| Metric | Formula / method | Target |
|--------|------------------|--------|
| Grade extraction accuracy | Correct grades ÷ total grades (labeled test set) | ≥95% |
| Character Error Rate (CER) | OCR edits ÷ total characters | ≤5% |
| Processing time | Mean upload-to-parse latency | ≤5 sec |

### Career Matching

| Metric | Method | Target |
|--------|--------|--------|
| Top-5 recommendation accuracy | Expected career in top 5 for labeled test profiles | ≥90% |
| Precision@5 | Relevant careers in top 5 ÷ 5 | ≥80% |
| User acceptance | Product Owner review of sample tracks (Medicine, Engineering, Business) | Pass all 3 tracks |

### RAG

| Metric | Method | Target |
|--------|--------|--------|
| Citation accuracy | Cited passage supports claim (manual review sample) | ≥95% |
| Unsupported responses | Answers without retrieval backing when docs exist | <5% |
| Hallucination rate | Contradicts rule engine or JSON facts | <5% |
| Average response time | Mean `/api/chat` latency | ≤7 sec |

---

## 8. Sprint Plan

The project requires **at least 3 sprints**. This plan uses **4 sprints** (~3 weeks each) to allow buffer for deployment, documentation, and final presentation.

### Sprint 0 - Team Formation & Conception *(Week 1)*

**Goal:** Align on hybrid scope, roles, tooling, and initial backlog.

| Task | Owner | Status |
|------|-------|--------|
| Finalize team; assign Product Owner, Scrum Master, Code Owner(s) | Kapembwa | ☐ |
| Sign Group Project Agreement | Kapembwa | ☑ |
| Create Trello board; link in README | Kapembwa Kangali | ☐ |
| Agree on hybrid architecture (Django + OCR + RAG) and repo structure | Kapembwa | ☐ |
| Product Owner drafts initial user stories (Epics A–E) | Kapembwa Kangali | ☐ |
| Set up GitHub repo; branch protection | Kapembwa Kangali | ☐ |
| Seed `data/zambian_careers.json` (30+ careers, 15+ institutions) | Kapembwa Kangali | ☐ |
| Collect initial RAG documents (UNZA/CBU admission guides, scholarship lists) | Kapembwa Kangali | ☐ |
| Sprint 1 planning meeting | Kapembwa | ☐ |

**Sprint 0 deliverable:** Approved product backlog, Django repo skeleton, Trello board live.

---

### Sprint 1 - Django Foundation, OCR & Matching MVP *(Weeks 2–4)*

**Sprint goal:** Students can upload a slip or enter grades manually and receive rule-based career matches.

| Story | Tasks | Owner |
|-------|-------|-------|
| US-A1 | GitHub Actions: Ruff lint, pytest on PR; branch protection on `main` | Kapembwa Kangali |
| US-A2 | README setup (Python 3.8+, Tesseract install); `.env.example`; `requirements.txt` | Kapembwa Kangali |
| US-A3 | Trello columns: Backlog, Sprint, In Progress, Review, Done | Kapembwa Kangali |
| US-B1 | `OCRService`: Tesseract + Pillow + `pypdf`; grade parser; grade review on Manual tab; `POST /api/upload` | Kapembwa Kangali |
| US-B2 | Manual grade form + validation; `POST /api/manual-entry` | Kapembwa Kangali |
| US-B3 | `CareerRecommendationEngine`; `GET /api/careers`, `/api/subjects`; results display | Kapembwa Kangali |
| US-C1 | Document loader (PDF/MD); ChromaDB setup; ingest script | Kapembwa Kangali |

**Definition of Done:**

- [ ] Upload or manual entry returns matched careers with institutions
- [ ] User can confirm/edit OCR grades before matching
- [ ] RAG documents ingested into ChromaDB
- [ ] CI runs on every PR
- [ ] Sprint demo recorded and shared with Product Owner (Kapembwa)

---

### Sprint 2 - RAG Chat, Hybrid Integration & Deployment *(Weeks 5–7)*

**Sprint goal:** Deployed app with chat that uses grades + match results as RAG context.

| Story | Tasks | Owner |
|-------|-------|-------|
| US-C2 | `POST /api/chat`: retrieve docs → generate answer | Kapembwa Kangali |
| US-C3 | Return source titles/URLs in chat response | Kapembwa Kangali |
| US-C4 | Prompt template: inject parsed grades + top career matches into RAG context | Kapembwa Kangali |
| US-C5 | Low-confidence retrieval fallback message | Kapembwa Kangali |
| US-B4 | Interest tags on manual entry; filter/rank matches | Kapembwa Kangali |
| US-D1 | Chat panel on results page; Bootstrap responsive layout | Kapembwa Kangali |
| US-D2 | Landing page with personas and how-it-works (OCR → match → chat) | Kapembwa Kangali |
| US-E2 | Deploy Django app to Render/Railway; Tesseract in Docker; HTTPS; link in README | Kapembwa Kangali |

**Definition of Done:**

- [ ] Public deployment URL in README
- [ ] Student uploads slip, sees matches, asks RAG follow-up with citations
- [ ] Sprint demo recorded on deployed environment

---

### Sprint 3 - Testing, Metrics & Documentation *(Weeks 8–10)*

**Sprint goal:** Production-quality code with automated tests, evaluation metrics, and complete design doc.

| Story | Tasks | Owner |
|-------|-------|-------|
| US-E1 | Unit tests: grade parser, matching engine, RAG helpers; integration tests; coverage ≥80% | Kapembwa Kangali |
| US-D3 | Session-based chat history (Django session + SQLite) | Kapembwa Kangali |
| US-D4 | Prompt tuning for guardian-friendly tone | Kapembwa Kangali |
| US-E3 | Complete `docs/testing/DESIGN_AND_TESTING.md` including metrics results, threat model, cost analysis | Kapembwa Kangali |
| - | Run OCR / matching / RAG evaluation against targets (Section 7) | Kapembwa Kangali |
| - | Code review pass; README polish; API documentation | Both |
| - | Expand career JSON + RAG docs (TVET, scholarships) | Kapembwa Kangali |

**Definition of Done:**

- [x] Evaluation metrics documented with actual results
- [x] CI includes test stage; all tests passing; coverage ≥80% on core services
- [x] Design and testing document complete in repo
- [x] Sprint demo recorded

---

### Sprint 4 - Final Submission & Presentation *(Weeks 11–12)*

**Sprint goal:** Final deliverables submitted; presentation recorded.

| Task | Owner |
|------|-------|
| Full regression test: OCR, manual entry, matching, chat on deployed app | Kapembwa Kangali |
| Verify all README links (repo, deploy, Trello, design doc) | Kapembwa Kangali |
| Script 15–20 min presentation (presenter speaks) | Kapembwa |
| Record presentation: camera + screen share + government ID | Kapembwa |
| Upload video to Google Drive (Anyone with link can view) | Kapembwa Kangali *(submitter)* |
| Upload signed Group Project Agreement final page | Kapembwa Kangali *(submitter)* |
| Optional: faculty check-in during Check-in Week | Kapembwa |

**Definition of Done:**

- [x] All submission requirements met
- [x] Presentation 15–20 minutes; presenter visible and audible
- [x] Single `.mp4` or `.mov` file on Google Drive

---

## 9. CI/CD Pipeline

```mermaid
flowchart LR
    A[Developer pushes branch] --> B[Open Pull Request]
    B --> C[GitHub Actions: Ruff lint]
    C --> D[GitHub Actions: pytest + coverage]
    D --> E[Code Owner Review]
    E --> F[Merge to main]
    F --> G[Docker Build]
    G --> H[Deploy to Render/Railway]
```

**GitHub Actions jobs (`.github/workflows/ci.yml`):**

1. **On pull request:** Ruff lint, `pytest` with coverage gate (≥80% on services), mocked LLM for RAG tests
2. **On merge to `main`:** Docker build, deploy to production with HTTPS
3. **Secrets:** `OPENAI_API_KEY`, deployment tokens in GitHub Secrets - never committed

---

## 10. Cost Analysis

Estimated monthly cost for deployment (free-tier first):

| Item | Cost |
|------|------|
| Render / Railway hosting | Free tier |
| GitHub + GitHub Actions | Free |
| ChromaDB (embedded) | Free |
| SQLite | Free |
| OpenAI embeddings (one-time ingest ~500 pages) | ~$5 |
| OpenAI chat API (demo + testing) | ~$10 |
| Tesseract / Docker | Free |
| **Estimated total** | **<$20** |

On-premises alternative would require server hardware and maintenance; cloud free tier is appropriate for project scope and deployment requirement.

---

## 11. Security & Threat Model

| Threat | Mitigation |
|--------|------------|
| **SQL injection** | Django ORM; parameterized queries only |
| **Prompt injection** | Sanitize user input; system prompt constrains LLM to career domain; no tool execution from chat |
| **Malicious file upload** | MIME type + extension validation; size limits; scan/store in isolated `uploads/`; delete after processing |
| **Malicious PDFs** | Parse with safe libraries; no script execution; reject encrypted/corrupt files |
| **API abuse / cost overrun** | Rate limiting on `/api/chat` and `/api/upload`; session throttling |
| **XSS** | Django template auto-escaping; CSP headers where supported |
| **CSRF** | Django CSRF middleware on all form POSTs |
| **Secret exposure** | API keys in env vars / GitHub Secrets only |
| **Data privacy** | Results slips deleted after OCR; session data minimal; no PII retained beyond active session without consent |

---

## 12. Ethical Considerations

- **Advisory only** - AI recommendations support exploration; they are not official admission decisions.
- **Verify with institutions** - UI prompts students to confirm requirements with universities and ECZ directly.
- **Transparency** - Rule-based eligibility uses explicit criteria in `zambian_careers.json`; RAG answers show citations.
- **Bias reduction** - Matching rules are auditable; avoid demographic inputs; document data sources.
- **Data minimization** - Uploaded slips processed and deleted; chat history scoped to session unless extended storage is consented.
- **Accessibility** - Design for students with varying literacy and device access (mobile-first, plain language).

---

## 13. Repository Structure

```
smart_career_guide/
├── .github/workflows/ci.yml
├── README.md
├── docs/
│   ├── ai-tooling/
│   ├── architecture/         # UML, interest chips
│   ├── deploy_/
│   ├── project-mgt/
│   ├── sprints/              # sprint_notes.md (Sprint 1–4)
│   ├── srs/
│   ├── testing/              # DESIGN_AND_TESTING.md
│   ├── sample_ecz_results/   # Anonymized demo slips
│   └── user-stories/
├── career_guidance/
│   ├── views.py
│   ├── urls.py
│   ├── models.py                 # UserSession, ChatHistory, OCRUpload, CareerResult
│   ├── services/
│   │   ├── ocr_service.py
│   │   ├── career_engine.py
│   │   └── rag_service.py
│   └── tests/
├── career_guidance_project/
├── backend/
│   ├── requirements.txt
│   ├── templates/
│   └── static/
├── data/
│   ├── zambian_careers.json
│   ├── zambian_universities.json
│   ├── documents/
│   └── evaluation/
├── scripts/
│   └── ingest_documents.py
├── manage.py
└── docker-compose.yml
```

---

## 14. Deliverables Checklist

| # | Deliverable | Location / Action | Sprint |
|---|-------------|-------------------|--------|
| 1 | GitHub repo with documented code | This repository | Sprint 0 |
| 2 | Deployed web app URL | README + Render/Railway | Sprint 2 |
| 3 | Agile task board link | README → Trello | Sprint 0 |
| 4 | Design and testing document | `docs/testing/DESIGN_AND_TESTING.md` | Sprint 3 |
| 5 | Demo video (15–20 min, presenter on camera) | https://drive.google.com/file/d/1RJ_K04syoyEovT6l7X9FNwx_ZYI8dnxE/view?usp=sharing | Done |
| 6 | Group Project Agreement (signed) | Signed and uploaded | Done |

---

## 15. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| OCR misreads grades from poor photos | Wrong career matches | Manual entry fallback; grade review step before matching |
| RAG contradicts rule engine | Incorrect or confusing advice | Inject match results into system prompt; JSON DB is source of truth |
| Evaluation targets not met | Lower rubric score | Document actual metrics + limitations; iterate in Sprint 3 |
| Limited Zambian education data online | Poor RAG quality | Curate docs in Sprint 0; expand corpus in Sprint 3 |
| Tesseract not available on host | OCR fails in production | Docker image with Tesseract; manual-entry fallback |
| LLM API costs | Budget overrun | Cache embeddings; rate-limit chat; budget <$20 |
| Team member availability | Sprint slip | Clear task ownership on Trello; weekly standups |
| Deployment issues on free tier | No public URL for grading | Deploy in Sprint 2; test cold-start and file upload limits |

---

## 16. Future Work

- **Reinforcement learning from user feedback** - Improve ranking from thumbs-up/down on matches  
- **Predictive admission probability** - ML model trained on historical entry patterns  
- **University API integration** - Real-time intake and cutoff data where APIs exist  
- **Holland Codes (RIASEC)** - Personality-based career matching  
- **Mobile app** - Flutter or React Native for offline-capable client  
- **Multilingual support** - English, Bemba, Nyanja, Tonga, Lozi  
- **Offline-first mode** - Cached career JSON and docs for schools with limited internet  
- **Scholarship database expansion** - Dedicated ingestion pipeline for bursary programs  
- **Student progress tracking** - Goals and milestones toward selected career paths  

---

## 17. Presentation Outline (15–20 min)

| Section | Time | Presenter |
|---------|------|-----------|
| Introduction: problem, users, hybrid approach, team roles | 2 min | Kapembwa Kangali |
| System design: context, component, OCR + RAG architecture | 3 min | Kapembwa Kangali |
| Live demo: upload slip → matches → RAG chat with citations | 8 min | Kapembwa Kangali (UI, backend/AI) |
| Testing, metrics, CI/CD, deployment, cost | 3 min | Kapembwa Kangali |
| Ethics, lessons learned & future work | 2 min | Kapembwa Kangali |
| Q&A buffer | 2 min | Kapembwa |
| **Government ID shown on camera** | - | Presenter at start |

---

## 18. Timeline Overview

```
Week  1    2    3    4    5    6    7    8    9   10   11   12
      |---- Sprint 0 ----|
           |------ Sprint 1 ------|
                        |------ Sprint 2 ------|
                                     |------ Sprint 3 ------|
                                                  |-- Sprint 4 --|
      ^                              ^                    ^
   Kickoff                      Check-in Week         Submit
```

---

Live status: [PROGRESS.md](PROGRESS.md) · [sprint_notes.md](../sprints/sprint_notes.md).

*Last updated after Sprint 3 close - stack matches the shipped app (Pillow OCR, extractive RAG, hashed embeddings).*
