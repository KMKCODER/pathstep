# PathStep - AI Tooling

**Author:** Kapembwa Kangali  
**Purpose:** Document AI used **in the product** and AI used **to build the product**, covering AI-based applications and AI tooling in support of software development.

---

## 1. Overview

PathStep is classified as an **AI system**: it combines classical OCR, a deterministic rule engine, and retrieval-augmented generation (RAG) for follow-up guidance.

| Layer | Role | Deterministic? |
|-------|------|----------------|
| OCR (Tesseract) | Extract subject–grade pairs from results slips | Partially (CV/OCR noise) |
| `CareerRecommendationEngine` | Score grades against Zambian career JSON | Yes - source of truth for eligibility |
| RAG chat (lexical retrieve + optional OpenAI) | Answer open-ended questions with citations | Extractive path is deterministic; rewrite is not |

**Design rule:** The rule engine decides eligibility. RAG explains and supplements; it must not contradict structured matches.

---

## 2. AI in the product

### 2.1 Stack

| Capability | Technology | Status | Location |
|------------|------------|--------|----------|
| OCR | Tesseract + `pytesseract` + Pillow | Implemented (no OpenCV) | `career_guidance/services/ocr_service.py` |
| Career matching | Rule-based engine over JSON | Implemented | `career_guidance/services/career_engine.py` |
| Embeddings | Hashed bag-of-words (`PathStepEmbeddingFunction`) | Optional Chroma; no model download | `career_guidance/services/rag_store.py` |
| Vector store | ChromaDB (embedded) | Optional; lexical retrieval always on | `career_guidance/services/rag_corpus.py` |
| LLM chat | Optional OpenAI rewrite (`gpt-4o-mini`) | Extractive fallback in CI | `career_guidance/services/rag_service.py` |
| Document ingest | Markdown/HTML/PDF → chunk → optional embed | Implemented | `scripts/ingest_documents.py` |
| RAG corpus | University / scholarship / HELSB / TEVET / career notes | 15 Markdown files + careers JSON | `data/documents/` |

Dependencies are declared in `backend/requirements.txt` (`langchain`, `langchain-openai`, `chromadb`, `pypdf`, `pytesseract`, `Pillow`). OpenCV is **not** used.

### 2.2 RAG pipeline (target architecture)

```text
data/documents/  →  ingest (chunk)  →  optional embeddings  →  ChromaDB
                                                         ↓
Student question + grades + top matches + session history
    →  retrieve (lexical + optional Chroma, boosted by chunk metadata)
    →  extractive answer
    →  optional LLM rewrite  →  answer + citations (including last_verified)
```

Prompt constraints (in `RAGService.build_prompt`):

- Plain language for Grade 12 students and guardians  
- Domain-limited to Zambian education, careers, and admissions  
- Prefer “I don’t know” over invention when context is weak  
- Do not contradict rule-engine career matches  

### 2.3 Configuration

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Optional chat rewrite (not required for extractive RAG) |
| `OPENAI_MODEL` | Chat model id (see `.env.example`) |

Core matching, OCR (with Tesseract installed), rankings, HELSB, PDF report, and extractive RAG work **without** an OpenAI key. Pytest never calls a live LLM.

### 2.4 Cost & operations

| Item | Estimate |
|------|----------|
| One-time document embeddings | ~$5 |
| Chat during testing + demo | ~$10 |
| Hosting / ChromaDB / SQLite | Free tier |
| **Target monthly** | **<$20** |

Mitigations: keep corpus curated and small; extractive answers avoid paid tokens in CI. Chat/upload rate limiting is a residual gap (documented in the design-doc threat model).

### 2.5 Safety & ethics (AI-specific)

| Concern | Approach |
|---------|----------|
| Hallucination | Citations required when retrieval succeeds; rule engine overrides eligibility claims |
| Prompt injection | Domain-scoped system prompt; no tool execution from chat; input length limits (Sprint 2) |
| Privacy | Process uploads for OCR then discard; minimal session data |
| Advisory use | UI/disclaimer: not an official admission decision |
| Transparency | Structured criteria live in auditable JSON; RAG cites sources |

See also [DESIGN_AND_TESTING.md](../testing/DESIGN_AND_TESTING.md) (threat model) and policy pages (`/privacy`, `/disclaimer`).

---

## 3. AI tooling in software development

Outcome: *show appropriate AI tooling in support of software development*.

| Tool / practice | How the team uses it | Human accountability |
|-----------------|----------------------|----------------------|
| **Cursor** (AI IDE) | Drafting services, tests, docs, refactors; exploring the codebase | Team reviews all generated code before merge |
| **Automated tests + CI** | Catch regressions from AI-assisted changes (`pytest`, Ruff, GitHub Actions) | CI must pass; Code Owners approve PRs |

### Team rules for AI-assisted work

1. **Never commit secrets** - API keys only in `.env` / host secrets; never paste keys into prompts.  
2. **Cite third-party code** - Do not present others’ code as your own without citation.  
3. **Prefer tests over trust** - New AI-suggested logic needs unit or API tests, especially OCR, matching, and RAG helpers.  
4. **Domain accuracy** - Career, HELSB, and university facts come from curated JSON/docs, not from model memory alone.  
5. **PR review** - The Code Owner (Kapembwa) reviews before merge to `main`.

---

## 4. Mapping to learning outcomes

| Outcome | How PathStep demonstrates it |
|---------|--------------------------------|
| AI-based applications | Hybrid OCR + matching + RAG architecture |
| AI engineering techniques | RAG pipeline pattern; prompt constraints; hybrid orchestration (rules → RAG context) |
| AI tooling for development | Cursor (and optional assistants) with review + CI gates |
| Testing of AI-related code | Unit/API tests for parser, engine, and RAG (mocked LLM); labeled eval sets |
| Cost / deploy awareness | Free-tier host + metered OpenAI; documented in design doc |

---

## 5. Evaluation metrics (AI quality)

Measured results are in [DESIGN_AND_TESTING.md](../testing/DESIGN_AND_TESTING.md) §11.5.

| Area | Metric | Target | Actual |
|------|--------|--------|--------|
| OCR | Grade extraction accuracy | ≥95% | 100% (synthetic transcripts) |
| Matching | Top-5 accuracy on labeled profiles | ≥90% | 100% |
| RAG | Citation accuracy (n=30) | ≥95% | 100% |
| RAG | Contradiction of rule engine | <5% | 0% |
| Chat | Mean `/api/chat` latency | ≤7 s | p50 58 ms local |

---

## 6. Residual gaps

| Item | Notes |
|------|-------|
| Photo OCR metrics | Labeled set is synthetic text/ECZ word-grade rows, not camera slips |
| Chat/upload rate limit | Not implemented on free-tier Render |
| Live LLM latency on prod | Sprint 3 numbers are local extractive RAG |

Progress against the wider plan: [PROGRESS.md](../project-mgt/PROGRESS.md).

---

## 7. Related docs

| Doc | Role |
|-----|------|
| [DESIGN_AND_TESTING.md](../testing/DESIGN_AND_TESTING.md) | Architecture, cost, threat model, metrics |
| [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md) | Context, class, ER, use-case, sequence |
| [SRS.md](../srs/SRS.md) | Functional/non-functional requirements |
| [PROGRESS.md](../project-mgt/PROGRESS.md) | Implementation status |
| [sprint_notes.md](../sprints/sprint_notes.md) | Sprint 1–4 notes and demo links |
| [RENDER_DEPLOY.md](../deploy_/RENDER_DEPLOY.md) | Optional OpenAI env on Render |

---

*Updated after Sprint 3 close: extractive RAG default, hashed embeddings, living UML.*
