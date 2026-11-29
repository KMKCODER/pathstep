# PathStep - User Story Sheet

**Product:** PathStep (Zambian Grade 12 career guidance)
**Source:** [PROJECT_PLAN.md](../project-mgt/PROJECT_PLAN.md) §6 Product Backlog
**Team:** Kapembwa Kangali (PO / Scrum Master / Backend / Frontend / DevOps / QA)
**Total:** 5 epics · **20 user stories** · **84 story points**

---

## 1. Epics (overview)

| Epic        | Name                                     | Goal                                                                                 |   Stories | SP |
| ----------- | ---------------------------------------- | ------------------------------------------------------------------------------------ | --------: | -: |
| **A** | Foundation & Infrastructure              | Repo, CI, local setup, and visible agile board so the team can build and track work. | US-A1–A3 |  6 |
| **B** | OCR & Career Matching (Structured Layer) | Students enter or upload grades and receive deterministic career matches.            | US-B1–B4 | 22 |
| **C** | RAG Chat (AI Layer)                      | Students ask follow-up questions grounded in curated documents with citations.       | US-C1–C5 | 24 |
| **D** | Web Application & UX                     | Responsive UI, clear landing page, session chat history, plain-language guidance.    | US-D1–D4 | 15 |
| **E** | Quality, Deployment & Submission         | Tests, public deploy, design/testing doc, and demo video.                   | US-E1–E4 | 18 |

### Epic → sprint map (planned)

| Epic | Primary sprints                              |
| ---- | -------------------------------------------- |
| A    | Sprint 0–1                                  |
| B    | Sprint 1–2                                  |
| C    | Sprint 1–2 (ingest early; chat in Sprint 2) |
| D    | Sprint 2–3                                  |
| E    | Sprint 2–4                                  |

---

## 2. Epic A - Foundation & Infrastructure

**Epic statement:** As a Project team, we need a reliable development foundation (GitHub, CI, docs, Trello) so that every later story can be built, reviewed, and demonstrated.

| ID              | As a…    | I want…                                                          | So that…                                 | Priority | SP | Planned sprint |
| --------------- | --------- | ----------------------------------------------------------------- | ----------------------------------------- | -------- | -: | -------------- |
| **US-A1** | developer | a GitHub repo with branch protection and CI                       | code is tested automatically on every PR  | Must     |  3 | Sprint 1       |
| **US-A2** | developer | a documented local dev setup (Python, Tesseract,`.env.example`) | any team member can run the app locally   | Must     |  2 | Sprint 1       |
| **US-A3** | team      | a Trello board linked from the README                             | all tasks and sprint progress are visible | Must     |  1 | Sprint 0–1    |

### Acceptance notes - Epic A

| ID    | Acceptance criteria                                                                                                        |
| ----- | -------------------------------------------------------------------------------------------------------------------------- |
| US-A1 | GitHub Actions runs Ruff + pytest on PRs to`main`; branch protection requires review/CI as agreed.                       |
| US-A2 | README documents install steps;`.env.example` and `backend/requirements.txt` exist; clean setup reaches a running app. |
| US-A3 | Trello board has Backlog / Sprint / In Progress / Review / Done; README links to the board.                                |

---

## 3. Epic B - OCR & Career Matching (Structured Layer)

**Epic statement:** As a Grade 12 student, I need to provide my ECZ grades (upload or manual) and see explainable career matches so I can explore realistic pathways.

| ID              | As a…           | I want…                                                                        | So that…                               | Priority | SP | Planned sprint |
| --------------- | ---------------- | ------------------------------------------------------------------------------- | --------------------------------------- | -------- | -: | -------------- |
| **US-B1** | Grade 12 student | to upload a photo/PDF of my results slip                                        | my grades are extracted automatically   | Must     |  8 | Sprint 1       |
| **US-B2** | student          | to enter my subject grades manually                                             | I can match even without a digital slip | Must     |  3 | Sprint 1       |
| **US-B4** | student          | to filter or rank matches by my stated interests (e.g. healthcare, engineering) | results reflect what I care about       | Should   |  3 | Sprint 2       |

### Acceptance criteria - Epic B

**US-B1 - Upload Grade 12 results slip**

- Given a valid upload (JPG, PNG, PDF, TIFF, BMP), the system extracts detectable subject–grade pairs.
- The user can review and edit extracted grades before matching runs.
- Invalid file types or oversize files are rejected with a clear error message.
- OCR processing targets ≤5 seconds mean latency under normal conditions.

**US-B2 - Manual grade entry**

- Given a completed form with valid ECZ grades (1–9), matching runs without upload.
- Invalid or missing required inputs show validation errors before matching (per current product rules).
- Manual entry produces the same match response schema as the OCR confirmation flow.

**US-B3 - Career matching**

- Given confirmed grades, the engine returns matches when criteria are met (empty list + clear message otherwise).
- Each match shows at least career name, institutions, minimum entry text, and match score/strength.
- Matching targets ≤3 seconds under normal load.

**US-B4 - Interest ranking**

- User can select zero or more interest chips.
- Selected interests adjust ranking via overlap with career interest tags.
- Matching still works when no interests are selected.

---

## 4. Epic C - RAG Chat (AI Layer)

**Epic statement:** As a student (or guardian), I need natural-language answers about admissions, scholarships, and next steps grounded in documents-and consistent with the rule engine.

| ID              | As a…        | I want…                                                                                                  | So that…                                     | Priority | SP | Planned sprint |
| --------------- | ------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------- | -------- | -: | -------------- |
| **US-C1** | system admin  | to ingest PDF/Markdown documents about Zambian universities and scholarships                              | the knowledge base is searchable              | Must     |  5 | Sprint 1       |
| **US-C2** | student       | to ask follow-up questions (e.g. scholarships at UNZA) and receive answers grounded in official documents | I get useful guidance beyond the JSON matches | Must     |  8 | Sprint 2       |
| **US-C3** | student       | to see source citations with each chat answer                                                             | I can verify the guidance                     | Must     |  3 | Sprint 2       |
| **US-C4** | Product Owner | RAG responses to use matched careers and grades as context and not contradict the rule engine             | hybrid advice stays consistent                | Must     |  5 | Sprint 2       |
| **US-C5** | Product Owner | the RAG pipeline to handle “I don’t know” gracefully when no relevant documents exist                  | the system does not invent facts              | Should   |  3 | Sprint 2       |

### Acceptance criteria - Epic C

**US-C1 - Document ingest**

- PDF/Markdown documents can be loaded into the vector store (e.g. ChromaDB) via an ingest path/script.
- Ingested corpus is queryable by the RAG service when configured.

**US-C2 - RAG follow-up chat**

- Given a student question and prior match context, the response cites at least one retrieved document when available.
- Response time targets ≤7 seconds mean when configured.
- Answers do not claim eligibility that the rule engine rejected.

**US-C3 - Citations**

- Successful grounded answers include document title / source reference.
- Citations name or link the ingested source used.

**US-C4 - Hybrid context**

- Chat requests may include grades and top matches; when supplied, they are injected into generation context.
- Prompt/orchestration instructs the model not to contradict rule-engine eligibility.

**US-C5 - Graceful unknown**

- When retrieval confidence is low or no docs match, the system returns a clear “I don’t know / verify with institution” style message instead of fabricating details.
- If LLM/API is not configured, chat returns a non-fatal unavailable message and matching remains usable.

---

## 5. Epic D - Web Application & UX

**Epic statement:** As a learner, teacher, or guardian, I need a clear, accessible web experience so PathStep is usable without local setup or technical training.

| ID              | As a…   | I want…                                                                               | So that…                               | Priority | SP | Planned sprint |
| --------------- | -------- | -------------------------------------------------------------------------------------- | --------------------------------------- | -------- | -: | -------------- |
| **US-D1** | student  | a responsive web interface (upload, manual entry, results, chat) on mobile and desktop | I can use PathStep on common devices   | Must     |  5 | Sprint 2       |
| **US-D2** | teacher  | a landing page explaining what the app does and who it is for                          | I can introduce it to learners quickly  | Must     |  2 | Sprint 2       |
| **US-D3** | user     | session-based conversation history                                                     | follow-up chat questions retain context | Should   |  5 | Sprint 3       |
| **US-D4** | guardian | readable, jargon-free summaries of career options and next steps                       | I can support the student’s decisions  | Could    |  3 | Sprint 3       |

### Acceptance notes - Epic D

| ID    | Acceptance criteria                                                                                                                                         |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| US-D1 | Core flows (manual/upload, results, chat panel) work on mobile and desktop viewports; layout remains usable without horizontal clipping of primary actions. |
| US-D2 | Landing page states product name, purpose (Zambian Grade 12 guidance), and how-it-works (upload/manual → match → chat).                                   |
| US-D3 | Chat history is associated with a session and available for follow-ups within that session.                                                                 |
| US-D4 | Results/chat copy is plain language; technical terms are avoided or briefly explained; tone suited to guardians.                                            |

---

## 6. Epic E - Quality, Deployment & Submission

**Epic statement:** As a project team and grader, we need tested, deployed, documented software plus a recorded demo so the project meets deliverable requirements.

| ID              | As a…    | I want…                                                                                      | So that…                                      | Priority | SP | Planned sprint |
| --------------- | --------- | --------------------------------------------------------------------------------------------- | ---------------------------------------------- | -------- | -: | -------------- |
| **US-E1** | developer | unit and integration tests for OCR parser, matching engine, and RAG API                       | regressions are caught in CI                   | Must     |  8 | Sprint 3       |
| **US-E2** | user      | the app deployed to a public URL (Render/Railway)                                             | stakeholders can access it without local setup | Must     |  5 | Sprint 2       |
| **US-E3** | grader    | a design and testing document in the repo explaining architecture decisions and test coverage | the submission is evaluable                    | Must     |  3 | Sprint 3       |
| **US-E4** | team      | a 15–20 minute demo video showing OCR, matching, and RAG chat on the deployed app            | Presentation requirements are met     | Must     |  2 | Sprint 4       |

### Acceptance criteria - Epic E

**US-E1 - Automated tests**

- Unit/integration coverage targets ≥80% on core services (`OCRService`, `CareerRecommendationEngine`, `RAGService`).
- CI fails the PR if lint/tests fail (and coverage gate if configured).

**US-E2 - Deployment**

- App reachable via HTTPS public URL documented in README.
- `/api/health` returns HTTP 200 on production.

**US-E3 - Design & testing document**

- `docs/testing/DESIGN_AND_TESTING.md` covers architecture, testing approach, and evaluation metrics results (or documented gaps).

**US-E4 - Demo video**

- Single `.mp4`/`.mov`, 15–20 minutes; presenter on camera; hosted on Google Drive.

---

## 7. Full backlog rollup (all stories)

| Epic | ID    | Priority | SP | Story (short)               | Status |
| ---- | ----- | -------- | -: | --------------------------- | ------ |
| A    | US-A1 | Must     |  3 | CI + branch protection      | Done |
| A    | US-A2 | Must     |  2 | Documented local setup      | Done |
| A    | US-A3 | Must     |  1 | Trello board in README      | Done |
| B    | US-B1 | Must     |  8 | Upload results slip (OCR)   | Partial - digital PDF/text strong; photo OCR unmeasured |
| B    | US-B2 | Must     |  3 | Manual grade entry          | Done |
| B    | US-B3 | Must     |  8 | Career matching results     | Done |
| B    | US-B4 | Should   |  3 | Interest-based ranking      | Done |
| C    | US-C1 | Must     |  5 | Document ingest / KB        | Done |
| C    | US-C2 | Must     |  8 | RAG follow-up chat          | Done |
| C    | US-C3 | Must     |  3 | Citations on answers        | Done |
| C    | US-C4 | Must     |  5 | Hybrid grades/match context | Done |
| C    | US-C5 | Should   |  3 | Graceful “I don’t know”  | Done |
| D    | US-D1 | Must     |  5 | Responsive UI               | Done |
| D    | US-D2 | Must     |  2 | Landing page                | Done |
| D    | US-D3 | Should   |  5 | Session chat history        | Done |
| D    | US-D4 | Could    |  3 | Guardian-friendly tone      | Done |
| E    | US-E1 | Must     |  8 | Automated tests in CI       | Done |
| E    | US-E2 | Must     |  5 | Public HTTPS deploy         | Done |
| E    | US-E3 | Must     |  3 | Design & testing doc        | Done |
| E    | US-E4 | Must     |  2 | Final demo video            | Done |

### Priority totals

| Priority      |      Stories |           SP |
| ------------- | -----------: | -----------: |
| Must          |           16 |           70 |
| Should        |            3 |           11 |
| Could         |            1 |            3 |
| **All** | **20** | **84** |

---

## 8. Personas referenced

| Persona             | Appears in                                      |
| ------------------- | ----------------------------------------------- |
| Grade 12 student    | US-B1, US-B2, US-B3, US-B4, US-C2, US-C3, US-D1 |
| Teacher / counselor | US-D2                                           |
| Guardian / parent   | US-D4                                           |
| Developer / team    | US-A1, US-A2, US-A3, US-E1, US-E4               |
| System admin        | US-C1                                           |
| Product Owner       | US-C4, US-C5                                    |
| End user (general)  | US-D3, US-E2                                    |
| Grader              | US-E3                                           |

---

Live status: [PROGRESS.md](../project-mgt/PROGRESS.md) · [sprint_notes.md](../sprints/sprint_notes.md).

*Keep this sheet aligned with Trello. Update priority or SP only through backlog refinement with the Product Owner.*
