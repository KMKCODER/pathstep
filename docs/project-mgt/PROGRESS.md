# PathStep - Progress

**As of:** Sprint 4 submitted  
**Compared against:** [PROJECT_PLAN.md](PROJECT_PLAN.md), and the current codebase  
**Overall:** Product, tests, design docs, three sprint demos, the signed Group Project Agreement, and the final presentation are in place.

---

## Summary

Structured matching, OCR parse, HELSB, rankings, PDF report, and RAG chat with citations are implemented and deployed. Sprint 3 closed evaluation metrics, an 80% coverage gate, session chat history, and guardian-friendly prompt copy. Architecture UML now sits with the design and testing document. Sprint notes are one file. Anonymized sample ECZ slips are kept in `docs/sample_ecz_results/` for upload demos.

| Lens | Estimate | Notes |
|------|----------|--------|
| Planned product (Epics A–E) | ~90% | E4 presentation recorded; photo OCR still partial |
| Submission package | Complete | Repo, deploy, Trello, design doc, three sprint demos, final video, agreement |
| Sprint stage | Sprint 4 | See [sprint_notes.md](../sprints/sprint_notes.md) |

---

## 1. Final deliverables

| # | Deliverable | Status | Evidence / action |
|---|-------------|--------|-------------------|
| 1 | GitHub repository (documented) | Done | Repo + README/SRS |
| 2 | Deployed web app URL | Done | https://pathpilot-6m5x.onrender.com/ |
| 3 | Agile task board (e.g. Trello) | Done | https://trello.com/b/IcSMVRZG/pathpilot |
| 4 | Design & testing document | Complete | `docs/testing/DESIGN_AND_TESTING.md` - metrics and UML |
| 5 | Recorded demo / presentation (15–20 min) | Done | https://drive.google.com/file/d/1RJ_K04syoyEovT6l7X9FNwx_ZYI8dnxE/view?usp=sharing |
| 6 | Signed Group Project Agreement | Done | Signed and uploaded |

**Sprint reviews (≥3 recorded demos)**

| Sprint | Status | Link |
|--------|--------|------|
| 1 | Recorded | https://drive.google.com/file/d/1Kgs-VA3fgeaai_aikkWqU_MYvursoP9F/view?usp=sharing |
| 2 | Recorded | https://drive.google.com/file/d/1XPGrmJliNtiTFcV73UHzOZJDvtDmwmeu/view?usp=sharing |
| 3 | Recorded | https://drive.google.com/file/d/1gDNqoiCoAZlZyAXju_LAb6bR1Lq0xEvS/view?usp=sharing |

**CI/CD:** `.github/workflows/ci.yml` runs Ruff + pytest with `--cov-fail-under=80` on `career_guidance/services`.

---

## 2. Journey checklist

| Item | Status |
|------|--------|
| Team formed; Product Owner + Scrum Master assigned | Done |
| Project agreed (hybrid AI system) | Done |
| Initial backlog / user stories | Done (`PROJECT_PLAN.md`) |
| ≥ 3 sprints with board + recorded demos | Done - Sprint 1, 2, and 3 Drive links in README |
| Working software toward requirements | Deployed MVP + RAG |
| Final presentation recorded | Done - Drive link in README |

---

## 3. Product progress (code vs plan)

| Area | Progress | Notes |
|------|----------|--------|
| Manual grade entry + validation | Done | API + UI |
| Career matching engine | Done | 30+ careers; strength, salary, HELSB hint, university links |
| ECZ points summary | Done | Best-six helper |
| University rankings | Done | Curated JSON |
| HELSB checker | Done | Advisory form + `/helsb` page |
| Landing, dark mode, policy pages | Done | Privacy, Terms, Disclaimer |
| PDF report | Done | Text-only themed PDF |
| OCR upload | Partial | Tesseract + Pillow; digital PDF text; anonymized sample slips in repo; photo quality not measured |
| Career database size | Done | 30+ careers in `zambian_careers.json` |
| RAG chat | Done | Corpus retrieve + citations; optional LLM rewrite; extractive fallback |
| Document ingestion | Done | Markdown/HTML/PDF chunking; `scripts/ingest_documents.py` |
| Session persistence (chat) | Done | `ChatHistory` on GET/POST `/api/chat` |
| Automated tests | Done | ~90% services coverage; eval harnesses; frontend smoke on live screens |
| Design artifacts | Done | UML, use cases, design-doc test map |
| Live deploy | Done | README URL |

### API endpoints

| Endpoint | Status |
|----------|--------|
| `GET /api/health` | Working |
| `GET /api/careers`, `/api/subjects`, `/api/universities` | Working |
| `POST /api/manual-entry` | Working |
| `POST /api/upload` | Working; OCR quality depends on Tesseract / text layer |
| `POST /api/helsb-check` | Working |
| `POST /api/report` | Working |
| `GET /api/chat` | Session history restore |
| `POST /api/chat` | RAG + citations; persists turns |

---

## 4. User story rollup (from project plan)

| Epic | Stories | Rough status |
|------|---------|----------------|
| A - Foundation | US-A1–A3 | CI/README/Trello linked |
| B - OCR & matching | US-B1–B4 | B2/B3/B4 done; B1 partial (photo OCR) |
| C - RAG chat | US-C1–C5 | Implemented with citations and fallback |
| D - Web UX | US-D1–D4 | D1/D2 done; D3 session history; D4 guardian tone |
| E - Quality & submission | US-E1–E4 | Done - presentation recorded and submitted |

---

## 5. Highest-impact next work

1. Keep the Drive links and deployed URL alive through grading (~4 weeks)  
2. Optional: chat/upload rate limiter; labeled photo OCR set  

---

## 6. Related docs

| Doc | Role |
|-----|------|
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | Sprints, stories, acceptance criteria |
| [DESIGN_AND_TESTING.md](../testing/DESIGN_AND_TESTING.md) | Architecture + testing (complete) |
| [UML_AND_ARCHITECTURE.md](../architecture/UML_AND_ARCHITECTURE.md) | Context, class, ER, use-case, sequence |
| [sprint_notes.md](../sprints/sprint_notes.md) | Combined Sprint 1–4 notes and demo links |
| [SRS.md](../srs/SRS.md) | Software requirements |
| [AI_TOOLING.md](../ai-tooling/AI_TOOLING.md) | Product AI stack + AI-assisted development |
| [RENDER_DEPLOY.md](../deploy_/RENDER_DEPLOY.md) | Deploy steps |

---

*Update this file at the end of each sprint.*
