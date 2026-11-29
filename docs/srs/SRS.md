# Software Requirements Specification (SRS)

<!-- markdownlint-disable MD060 -->

**Product:** PathStep  
**Version:** 2.2  
**Date:** July 2026  
**Status:** Draft requirements baseline for review and approval  
**Standard basis:** Tailored to ISO/IEC/IEEE 29148:2018  
**Repository:** [github.com/KMKCODER/smart_career_guide](https://github.com/KMKCODER/smart_career_guide)  

## Document Control

| Attribute | Value |
|-----------|-------|
| Document owner | Kapembwa Kangali, Product Owner |
| Author | Kapembwa Kangali |
| Approvers | Product Owner; Scrum team; stakeholders |
| Intended audience | Development team, faculty/graders, users, maintainers |
| Classification | Academic project - public repository |
| Baseline trigger | Approval by Product Owner after team review |
| Change control | Changes after baselining require a documented issue/board item, impact review, approval, and revision-history entry |

## Approval Record

| Role | Name | Decision | Date |
|------|------|----------|------|
| Product Owner | Kapembwa Kangali | Pending | - |

**Related documents:** [PROJECT_PLAN.md](../project-mgt/PROJECT_PLAN.md), [DESIGN_AND_TESTING.md](../testing/DESIGN_AND_TESTING.md), [README.md](../../README.md)

---

## Table of Contents

1. [Introduction](#1-introduction)  
2. [Overall Description](#2-overall-description)  
3. [System Features and Functional Requirements](#3-system-features-and-functional-requirements)  
4. [External Interface Requirements](#4-external-interface-requirements)  
5. [Non-Functional Requirements](#5-non-functional-requirements)  
6. [System Models](#6-system-models)  
7. [Data Requirements](#7-data-requirements)  
8. [Constraints, Assumptions, and Dependencies](#8-constraints-assumptions-and-dependencies)  
9. [Verification, Validation, and Acceptance](#9-verification-validation-and-acceptance)  
10. [Requirements Traceability and Management](#10-requirements-traceability-and-management)  
11. [Supporting Information and Appendices](#11-supporting-information-and-appendices)  

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines the functional and non-functional requirements for **PathStep**, a hybrid AI web application that helps Zambian Grade 12 students explore careers and institutions using exam results, rule-based matching, and retrieval-augmented (RAG) chat.

This document is the authoritative requirements baseline for design, implementation, testing, and final evaluation.

This SRS **tailors** the software requirements specification content and requirements-engineering principles of ISO/IEC/IEEE 29148:2018 to the size and academic context of this project. It is not a claim of third-party certification or complete organizational-process conformity.

### 1.2 Scope

#### In scope (v1)

- Web UI for Grade 12 students (desktop and mobile browsers), including brand-led landing, dark/light theme, and policy pages
- Upload of ECZ/results-slip images with OCR grade extraction (modern drag-and-drop upload)
- Manual subject–grade entry with a searchable ECZ subject table and interest chips
- Advisory ECZ points summary (best six subjects including English) with strength scale
- Rule-based career recommendation against a curated Zambian careers database
- Enriched match cards: strength label, advisory salary range, HELSB hint, university website links
- University rankings display citing uniRank and EduRank 2026 sources
- Advisory HELSB loan eligibility checker
- Persistent floating chat panel for follow-up questions with document citations (when RAG is configured)
- Session-scoped storage of uploads, matches, and chat history
- REST API supporting the UI flows
- CI (lint + tests), Docker packaging, and public deployment (free tier)

#### Out of scope (v1)

- Official university admission decisions or live enrollment APIs
- Official HELSB application submission or real-time HELSB API integration
- User accounts, long-term student profiles, or authentication portals
- Mobile native apps (iOS/Android)
- Multilingual UI beyond English
- Prediction of admission probability using ML models
- Holland Codes / psychometric testing
- Offline-first school deployments

### 1.3 Definitions, Acronyms, and Abbreviations

| Term | Definition |
|------|------------|
| **ECZ** | Examinations Council of Zambia |
| **Grade (ECZ)** | Score scale 1–9 where **1 is best** and **9 is fail** |
| **OCR** | Optical Character Recognition |
| **RAG** | Retrieval-Augmented Generation |
| **PO** | Product Owner |
| **NFR** | Non-Functional Requirement |
| **FR** | Functional Requirement |
| **Credit** | Common shorthand for a pass-level grade meeting entry rules (institution-specific) |
| **Career match** | Ranked recommendation produced by `CareerRecommendationEngine` |
| **Citation** | Source document reference returned with a RAG answer |
| **ECZ points** | Advisory aggregate equal to the sum of grades for the best six subjects including English (lower total is stronger) |
| **HELSB** | Higher Education Loans and Scholarships Board (Zambia) |
| **Match strength** | Qualitative label (Excellent / Strong / Good / Fair / Weak) derived from match score and requirements met |
| **uniRank / EduRank** | Third-party public university ranking sources cited in the rankings UI |

### 1.4 References

1. ISO/IEC/IEEE 29148:2018, *Systems and software engineering - Life cycle processes - Requirements engineering*  
2. ISO/IEC/IEEE 12207:2017, *Systems and software engineering - Software life cycle processes*  
3. Project Plan - `docs/project-mgt/PROJECT_PLAN.md`  
4. Design and Testing Document - `docs/testing/DESIGN_AND_TESTING.md`  
5. Django Software Foundation - Django Documentation  
6. ECZ grading conventions (Grade 1–9) as used in Zambian secondary results  
7. uniRank 2026 Zambian University Ranking - https://www.unirank.org/zm/ranking/  
8. EduRank 2026 best universities in Zambia - https://edurank.org/geo/zm/  

### 1.5 Overview of this Document

Section 2 records the product context, stakeholders, operational concept, needs, and allocation. Section 3 specifies uniquely identified functional requirements. Sections 4–5 cover interfaces and quality requirements. Sections 6–8 describe system models, data, constraints, and dependencies. Sections 9–10 define verification, validation, traceability, and change control. Section 11 provides supporting information.

### 1.6 Requirement Language and Conventions

Requirements in this specification follow these rules:

- **“Shall”** denotes a mandatory, verifiable requirement.
- **“Should”** denotes a recommendation or planned capability that may be deferred through approved change control.
- **“May”** denotes permission or an optional capability.
- Explanatory text, goals, examples, and rationale are not requirements unless assigned a unique requirement ID.
- Each requirement shall be necessary, implementation-independent where practicable, singular, unambiguous, feasible, and verifiable.
- Numeric requirements state units and test conditions where known. Unresolved values are recorded as TBDs rather than silently assumed.
- Requirement IDs are permanent. A retired ID shall not be reused.

### 1.7 Requirement Attributes

Each requirement is managed with the following attributes. Where an attribute is not printed beside every requirement, Section 10 supplies the group-level baseline.

| Attribute | Meaning |
|-----------|---------|
| ID | Unique, stable identifier |
| Statement | Required capability or quality written with “shall” |
| Source | Stakeholder need, regulation, project constraint, or derived requirement |
| Rationale | Why the requirement is necessary |
| Priority | Must, Should, or Could |
| Status | Proposed, Approved, Implemented, Verified, Deferred, or Retired |
| Owner | Role responsible for clarification and maintenance |
| Verification method | Test, Demonstration, Inspection, or Analysis |
| Traces to | Parent stakeholder need, design element, and test evidence |

---

## 2. Overall Description

### 2.1 Product Perspective

PathStep is a **new, standalone web system** with three cooperating layers:

1. **Input layer** - OCR upload or manual grade entry  
2. **Structured layer** - Deterministic career matching from `zambian_careers.json`  
3. **AI layer** - RAG chat over curated education documents, grounded by match context  

The system does **not** replace institutional admission offices. Recommendations are **advisory**.

```text
  Student / Teacher / Guardian
              |
              v
     +------------------+
     |  Web UI (Browser)|
     +--------+---------+
              |
              v
     +------------------+
     | Django + Services|
     +---+----+----+----+
         |    |    |
         v    v    v
     Careers OCR  RAG
      JSON       Chroma/LLM
```

### 2.2 Product Functions (Summary)

| ID | Function | Description |
|----|----------|-------------|
| F1 | Health check | Report service availability |
| F2 | List careers | Expose the curated career database |
| F3 | List subjects | Expose supported subject names for forms |
| F4 | OCR upload | Accept results-slip images; extract grades |
| F5 | Manual entry | Accept and validate manual grades and optional interests |
| F6 | Career matching | Score and rank careers against grades (± interests) |
| F7 | Present matches | Show strength, salary, HELSB hint, institutions with websites |
| F8 | ECZ points | Compute advisory best-six points and strength scale |
| F9 | University rankings | Display uniRank/EduRank ranks with source citations |
| F10 | HELSB checker | Provide advisory loan-readiness assessment |
| F11 | RAG chat | Answer follow-ups via persistent chat panel with citations |
| F12 | Theme & policies | Dark/light theme toggle; privacy, terms, disclaimer pages |
| F13 | Session memory | Keep session-scoped grades/matches/chat where implemented |
| F14 | Ops / deploy | Run via local or containerized deployment with CI |

### 2.3 User Classes and Characteristics

| User class | Characteristics | Primary goals |
|------------|-----------------|---------------|
| **Grade 12 student** | Limited career info; mobile-first; ECZ results available | Get matches quickly; ask scholarship/admission questions |
| **Teacher / counselor** | Guides many learners; needs consistent structure | Reuse tool for multiple students; clear explanations |
| **Guardian / parent** | May be non-technical; wants trustworthy, plain language | Understand options and next steps |
| **Developer / ops** | Team members maintaining the system | Deploy, test, extend careers/docs |

### 2.4 Operating Environment

| Item | Requirement |
|------|-------------|
| Client | Modern browsers (Chrome, Firefox, Edge, Safari); mobile and desktop |
| Server | Python 3.12+ recommended; Django 5.x/compatible; Tesseract OCR on host/container |
| Data stores | SQLite (sessions/audit); ChromaDB (vectors); JSON career file |
| External services | OpenAI API (or compatible) for embeddings and chat completion |
| Hosting | Free-tier cloud (Render / Railway or equivalent) with HTTPS |

### 2.5 Design and Implementation Constraints

- The project requires GitHub repository, agile board link, design/testing document, CI/CD evidence, and a deployed web URL when applicable.  
- Career **eligibility truth** lives in structured JSON; RAG must not override hard eligibility.  
- ECZ grade scale is 1 (best) through 9 (worst).  
- Free-tier cost budget target: **under ~$20/month** for API + hosting during the project.  
- Uploaded slips are treated as sensitive; process and minimize retention (delete after OCR where practicable).  
- English-language UI and document corpus for v1.

### 2.6 Assumptions and Dependencies

#### Assumptions

- Users have internet access for the deployed app.  
- ECZ results slips contain readable subject names and numeric grades.  
- Career and institution data in JSON is maintained by the Product Owner as “source of truth” for matching.  
- Extractive RAG answers from the curated corpus without a live LLM. An OpenAI key is optional for rewrite.

#### Dependencies

- Tesseract OCR installation (photos / scanned PDF pages)  
- Curated Markdown in `data/documents/`  
- GitHub Actions for CI  
- OpenAI API key only if LLM rewrite is enabled  

### 2.7 User Documentation

- `README.md` - setup, API overview, sample grade tracks  
- `docs/testing/DESIGN_AND_TESTING.md` - architecture and test strategy  
- `docs/architecture/UML_AND_ARCHITECTURE.md` - UML and architecture diagrams  
- `docs/sprints/sprint_notes.md` - Sprint 1–4 notes and demo links  
- `docs/sample_ecz_results/` - anonymized slips for upload demos  
- In-app advisory footer and plain-language guidance  

### 2.8 Stakeholders and Stakeholder Needs

| Need ID | Stakeholder | Need statement | Success measure | Source |
|---------|-------------|----------------|-----------------|--------|
| SN-01 | Grade 12 student | Students need to enter or extract results without specialist assistance. | A learner completes either input flow and can correct detected grades. | Project concept; user story US-B1/B2 |
| SN-02 | Grade 12 student | Students need career options that are explainable and related to their grades. | Ranked results show requirements met, institutions, and entry text. | US-B3 |
| SN-03 | Student / guardian | Users need trustworthy answers about admissions and funding. | Grounded answers cite sources and defer when evidence is absent. | US-C2/C3/C5 |
| SN-04 | Teacher / counselor | Counselors need a consistent tool usable for different learners. | Core workflow works without account creation and resets by session. | Target-user analysis |
| SN-05 | Product Owner | Eligibility guidance must remain deterministic and auditable. | Rule-engine output is traceable to version-controlled career data; RAG does not override it. | Project architecture decision |
| SN-06 | Maintainer / QA | The team needs a maintainable, testable, deployable system. | CI passes, core-service coverage reaches target, and setup is documented. | US-A1/A2/E1/E2 |
| SN-07 | Grader | The submission needs evidence that required engineering practices and deliverables were completed. | Repository contains SRS, design/testing evidence, CI, deployment and board links. | Project requirements |
| SN-08 | Data subject | Learners need results-slip data handled with minimal exposure. | Uploads are validated, processed temporarily, and deleted after processing. | Privacy analysis |

### 2.9 Operational Concept

#### Normal operation

1. A user opens the public web application without creating an account.
2. The user uploads a results slip or manually enters ECZ grades (optionally selecting interests).
3. For OCR input, the user reviews and corrects extracted grades.
4. The system computes an advisory ECZ points summary and the rule engine compares grades with the approved career dataset.
5. Ranked match cards show strength, salary guidance, HELSB hints, and university website links.
6. The user may browse university rankings, run the HELSB eligibility checker, and ask follow-up questions in the chat panel.
7. The user verifies consequential admissions and funding decisions with the named institution and HELSB.

#### Degraded operation

- If OCR is unavailable or cannot parse the image, manual entry remains available.
- If the LLM, vector store, or API key is unavailable, structured matching remains available and chat reports its unavailable state.
- If no career qualifies or no relevant document is retrieved, the system gives a clear non-deceptive response.

#### Maintenance operation

- Authorized maintainers update the version-controlled career dataset and document corpus through reviewed repository changes.
- CI performs linting and automated testing before changes are accepted.

### 2.10 Apportioning and Allocation of Requirements

| Capability | Allocated component | Release |
|------------|---------------------|---------|
| Landing, forms, results, chat display | Browser templates/static assets | v1 |
| Validation, orchestration, JSON API | Django views | v1 |
| OCR and grade parsing | `OCRService` + Tesseract | v1 |
| Deterministic matching | `CareerRecommendationEngine` + career JSON | v1 |
| Retrieval and generated answers | `RAGService` + ChromaDB + LLM provider | v1 |
| Session/audit persistence | Django sessions + SQLite models | v1 / incremental |
| Native mobile, multilingual, predictive admission | Unallocated future work | Post-v1 |

---

## 3. System Features and Functional Requirements

Requirements use IDs: **FR-&lt;area&gt;-&lt;nn&gt;**. Priority: **Must** / **Should** / **Could**. Requirement groups trace to stakeholder needs and verification evidence in Section 10.

### 3.1 Landing and Information (FR-UI)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-UI-01 | The system shall provide a landing page that states the product name, purpose (Zambian Grade 12 guidance), and high-level how-it-works (upload/manual → match → chat). | Must |
| FR-UI-02 | The UI shall be responsive for common mobile and desktop viewports. | Must |
| FR-UI-03 | The system shall display an advisory notice that recommendations are not official admission decisions and should be verified with institutions/ECZ/HELSB. | Must |
| FR-UI-04 | The system shall provide a dark/light theme toggle that persists the user’s preference in local storage and respects system preference when unset. | Should |
| FR-UI-05 | The system shall provide Privacy Policy, Terms of Use, and Disclaimer pages linked from the site footer. | Must |
| FR-UI-06 | The system shall provide a persistent floating chat panel accessible from navigation without requiring a prior match. | Must |
| FR-UI-07 | Grade entry shall be presented as selectable tabs with Manual Grade Entry as the default tab and Upload Results Slip as the secondary tab. | Must |

### 3.2 Results Slip Upload and OCR (FR-OCR)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-OCR-01 | The system shall accept results-slip uploads in JPG, JPEG, PNG, PDF, TIFF, and BMP formats. | Must |
| FR-OCR-02 | The system shall reject unsupported file types with a clear error message. | Must |
| FR-OCR-03 | The system shall reject files exceeding the configured maximum size (default 10 MB). | Must |
| FR-OCR-04 | The system shall extract subject–grade pairs from valid uploads using OCR (Tesseract) and parsing. | Must |
| FR-OCR-05 | The system shall allow the user to review and edit extracted grades before career matching. | Must |
| FR-OCR-06 | If OCR cannot extract grades, the system shall return a recoverable error and guide the user to manual entry. | Must |
| FR-OCR-07 | The system shall remove each uploaded file from temporary storage after OCR completes or fails. | Must |

#### Acceptance criteria (FR-OCR)

Given a clear sample slip or synthetic OCR text with known grades, extracted pairs shall match expected subjects/grades after optional user correction; invalid files shall be rejected without crashing the session.

### 3.3 Manual Grade Entry (FR-MAN)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-MAN-01 | The system shall allow users to enter subject grades manually without an upload. | Must |
| FR-MAN-02 | Grades shall be integer values from 1 to 9 inclusive. | Must |
| FR-MAN-03 | English grade shall be required before matching proceeds. | Must |
| FR-MAN-04 | The system shall return validation errors for missing required fields or invalid values before matching. | Must |
| FR-MAN-05 | Manual entry and OCR-confirmed grades shall produce the same match response schema. | Must |
| FR-MAN-06 | The system shall present a searchable table of pre-listed Zambian/ECZ subjects with Subject and Grade columns. | Must |
| FR-MAN-07 | The system shall allow users to select zero or more interest chips that are passed to the matching engine. | Must |

### 3.4 Career Matching Engine (FR-MATCH)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-MATCH-01 | The system shall load careers from `data/zambian_careers.json` (or configured path). | Must |
| FR-MATCH-02 | For each career with `required_subjects`, the engine shall compare student grades using ECZ semantics (lower numeric grade is better; student grade ≤ required maximum means met). | Must |
| FR-MATCH-03 | The engine shall compute a score reflecting requirements met (and optional interest overlap). | Must |
| FR-MATCH-04 | The system shall return a ranked list of top matches (default up to 10). | Must |
| FR-MATCH-05 | Each match shall include at least: career name, field, description, score, match strength label, institutions (with website when known), minimum entry text, requirements met summary, advisory salary range, and HELSB eligibility hint. | Must |
| FR-MATCH-06 | When no requirements are met for any career, the system shall return an empty match list with a clear UI message. | Must |
| FR-MATCH-07 | The system shall accept optional interest tags and adjust ranking using interest overlap. | Must |
| FR-MATCH-08 | Matching shall complete within the performance target defined in NFR-PERF-01 under normal load. | Must |
| FR-MATCH-09 | The system shall return an advisory `ecz_summary` with points total, counted subjects, method description, and strength scale for the submitted grades. | Must |

#### Labeled sample tracks (acceptance)

| Track | Example grades | Expectation |
|-------|----------------|-------------|
| Medicine | Eng 1, Math 2, Bio 1, Chem 1, Phys 2 | Health careers (e.g., Medical Doctor, Clinical Officer) appear in top results |
| Engineering | Eng 3, Math 2, Phys 2, Chem 3 | Engineering careers appear in top results |
| Business | Eng 4, Math 5, Acc 3, Commerce 4, Econ 4 | Business careers appear in top results |

### 3.5 Career and Subject Catalog (FR-CAT)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-CAT-01 | `GET /api/careers` shall return the career database as JSON. | Must |
| FR-CAT-02 | `GET /api/subjects` shall return the set of subjects derived from the career database and ECZ subject list. | Must |
| FR-CAT-03 | The release career dataset shall contain curated Zambian careers spanning major fields (Health, Engineering, Business, Education, Agriculture, Legal). | Must |
| FR-CAT-04 | Career records shall support salary range, HELSB eligibility, scholarships, and institution short names resolvable to websites. | Must |

### 3.6 University Rankings (FR-UNI)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-UNI-01 | The system shall display Zambian university rankings loaded from `data/zambian_universities.json`. | Must |
| FR-UNI-02 | Rankings shall present separate uniRank and EduRank rank columns where available. | Must |
| FR-UNI-03 | The UI and API shall cite ranking sources with links to uniRank and EduRank. | Must |
| FR-UNI-04 | `GET /api/universities` shall return universities, sources, and a disclaimer that ranks are not an official government league table. | Must |
| FR-UNI-05 | University records should include a website URL used when rendering match-card institution links. | Must |

### 3.7 HELSB Eligibility Checker (FR-HELSB)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-HELSB-01 | The system shall provide an advisory HELSB loan eligibility form covering citizenship, admission offer, institution, credits, English grade, income band, and existing funding. | Must |
| FR-HELSB-02 | `POST /api/helsb-check` shall return status (`likely` / `possible` / `not_likely`), summary, blockers, warnings, reasons, next steps, and a disclaimer. | Must |
| FR-HELSB-03 | The UI shall state that the checker does not replace official HELSB assessment. | Must |

### 3.8 RAG Chat (FR-RAG)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-RAG-01 | The system shall accept a natural-language question via `POST /api/chat`. | Must |
| FR-RAG-02 | The system shall accept optional grades and prior match results in a chat request and, when supplied, shall include them in the generation context. | Must |
| FR-RAG-03 | When the knowledge base and LLM are configured, answers shall be grounded in retrieved document chunks. | Must |
| FR-RAG-04 | Each successful grounded answer shall include one or more citations (document title / source reference). | Must |
| FR-RAG-05 | The system prompt / orchestration shall instruct the model not to contradict rule-engine eligibility. | Must |
| FR-RAG-06 | When retrieval confidence is low or no relevant documents exist, the system shall respond with a graceful “I don’t know / verify with institution” style message rather than inventing facts. | Should |
| FR-RAG-07 | If the LLM/API is not configured, the system shall return a clear non-fatal message explaining that chat is unavailable while leaving matching usable. | Must |
| FR-RAG-08 | Chat latency shall meet NFR-PERF-03 under normal conditions when configured. | Must |

### 3.9 Session and Persistence (FR-SES)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-SES-01 | The system shall associate interacting users with a session identifier suitable for correlating uploads, matches, and chat. | Should |
| FR-SES-02 | The data model shall support `UserSession`, `OCRUpload`, `CareerResult`, and `ChatHistory` records as defined in Section 7. | Must |
| FR-SES-03 | The system shall not require a long-term user account for core matching flows. | Must |

### 3.10 Operations and Health (FR-OPS)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-OPS-01 | `GET /api/health` shall return HTTP 200 with a JSON status indicating the service is healthy. | Must |
| FR-OPS-02 | The repository shall include dependency declarations and documented local setup steps. | Must |
| FR-OPS-03 | Continuous integration shall run lint and automated tests on pull requests to `main`. | Must |
| FR-OPS-04 | The submitted web application shall be reachable via HTTPS public URL documented in the README. | Must |

---

## 4. External Interface Requirements

### 4.1 User Interfaces

| Element | Requirement |
|---------|-------------|
| Navigation | Clear product branding, section links, theme toggle, and chat launch control |
| Upload form | Modern drag-and-drop zone; format chips; status/error feedback |
| Manual form | Searchable Subject/Grade table; interest chips; clear-all control |
| ECZ summary | Points total, subjects counted, and strength scale above matches |
| Results area | Match cards with strength, salary, HELSB hint, and university links |
| Rankings | Table of universities with uniRank and EduRank columns and source citations |
| HELSB form | Eligibility inputs and advisory result panel |
| Chat panel | Floating panel with message list, input, and assistant replies |
| Policy pages | Privacy, Terms, and Disclaimer linked from the footer |
| Errors | Human-readable messages; no raw stack traces to end users |

### 4.2 Hardware Interfaces

None beyond standard client devices (phone/laptop) and cloud/host CPU/memory for OCR and Django.

### 4.3 Software Interfaces

| Interface | Protocol | Notes |
|-----------|----------|-------|
| Browser ↔ Django | HTTPS/HTTP | HTML pages + JSON API |
| Django ↔ Tesseract | Local process/library | via pytesseract |
| Django ↔ OpenAI | HTTPS API | embeddings + chat |
| Django ↔ ChromaDB | Local embedding store | vector retrieval |
| Django ↔ SQLite | File DB | sessions/audit |
| GitHub Actions | CI | lint + pytest |

### 4.4 Communications Interfaces

- JSON request/response for API endpoints  
- Multipart form-data for file upload  
- UTF-8 encoding  
- CSRF protection for browser form POSTs as applicable; documented exception handling for API clients if CSRF exempt in development  

### 4.5 API Contract (v1)

| Method | Endpoint | Request | Success response | Error |
|--------|----------|---------|------------------|-------|
| GET | `/api/health` | - | `{ "status": "ok", "service": "pathstep" }` | 5xx |
| GET | `/api/careers` | - | `{ "careers": [ ... ] }` | 5xx |
| GET | `/api/subjects` | - | `{ "subjects": [ ... ] }` | 5xx |
| GET | `/api/universities` | - | `{ "universities": [...], "sources": [...], "disclaimer": "..." }` | 5xx |
| POST | `/api/upload` | multipart `file` | `{ "grades": {...}, "message": "..." }` | 400/422 |
| POST | `/api/manual-entry` | JSON `{ "grades": {...}, "interests": [] }` | `{ "grades": {...}, "matches": [...], "ecz_summary": {...} }` | 400 |
| POST | `/api/helsb-check` | JSON eligibility fields | `{ "status": "...", "summary": "...", "blockers": [], ... }` | 400 |
| POST | `/api/chat` | JSON `{ "question": "...", "grades"?, "matches"? }` | `{ "answer": "...", "citations": [...] }` | 400 |

---

## 5. Non-Functional Requirements

### 5.1 Performance (NFR-PERF)

Unless otherwise stated, latency shall be measured server-side at the API boundary using valid requests, after one warm-up request, on the selected production environment. Results shall report sample size, mean, p95, environment, and date.

| ID | Requirement | Verification |
|----|-------------|--------------|
| NFR-PERF-01 | For at least 30 valid manual-entry requests under single-user warm conditions, the system shall return career matches with a mean latency of no more than 3 seconds and a p95 latency of no more than 5 seconds. | Performance test |
| NFR-PERF-02 | For at least 20 supported images no larger than 5 MB under single-user warm conditions, the system shall complete upload-to-parse processing with a mean latency of no more than 5 seconds; the report shall identify any sample exceeding 10 seconds. | Performance test |
| NFR-PERF-03 | For at least 20 grounded questions under single-user warm conditions, the configured RAG service shall return a response with a mean latency of no more than 7 seconds; external-provider delays shall be reported separately where measurable. | Performance test / analysis |
| NFR-PERF-04 | Before release, the team shall execute a documented load test at 200 simulated concurrent sessions for the manual matching endpoint and record throughput, error rate, and p95 latency. Acceptance requires an HTTP 5xx rate below 1%; any free-tier limitation shall be documented. | Load test / analysis |

### 5.2 Availability and Reliability (NFR-REL)

| ID | Requirement |
|----|-------------|
| NFR-REL-01 | During the defined seven-day evaluation window, the deployed service shall achieve at least 99% measured availability, excluding announced maintenance and documented hosting-provider outages. |
| NFR-REL-02 | When OCR or RAG fails, the system shall return a controlled user-facing error without exposing a stack trace, and manual career matching shall remain usable. |
| NFR-REL-03 | The production readiness check shall call `/api/health` and shall accept deployment only when it returns HTTP 200 and a JSON status of `ok`. |

### 5.3 Security (NFR-SEC)

| ID | Requirement |
|----|-------------|
| NFR-SEC-01 | The production deployment shall redirect HTTP requests to HTTPS and shall not serve application content over plaintext HTTP. |
| NFR-SEC-02 | The system shall obtain API keys and the production `SECRET_KEY` from environment variables or deployment secrets; automated secret scanning and inspection shall find no committed live credentials. |
| NFR-SEC-03 | Before OCR processing, the system shall validate upload size, extension, and detected media type against the approved allowlist and shall reject mismatches. |
| NFR-SEC-04 | All relational database access shall use the Django ORM or parameterized queries; application code shall not construct SQL by concatenating user input. |
| NFR-SEC-05 | The UI shall escape untrusted content before rendering and shall not insert untrusted chat content as executable HTML. |
| NFR-SEC-06 | State-changing browser requests shall use Django CSRF protection unless an approved API authentication and compensating-control design is documented. |
| NFR-SEC-07 | Production controls shall limit `/api/upload` and `/api/chat` requests per source/session; the configured thresholds and HTTP 429 behavior shall be documented and tested. |
| NFR-SEC-08 | The RAG service shall enforce a domain-scoped system instruction and configurable input-length limits, and retrieved document text shall not be treated as executable instructions. |
| NFR-SEC-09 | The system shall delete a temporary uploaded results-slip file immediately after OCR succeeds or fails, and in all cases within 15 minutes of receipt. |

### 5.4 Usability and Accessibility (NFR-USA)

| ID | Requirement |
|----|-------------|
| NFR-USA-01 | User-facing guidance shall use plain language suitable for Grade 12 learners and shall define unavoidable technical terms. |
| NFR-USA-02 | Every input shall have an accessible label, and every validation failure shall identify the affected field and a corrective action. |
| NFR-USA-03 | The release UI shall meet WCAG 2.1 Level AA for keyboard operation, form labels, visible focus, text contrast, and error identification, as assessed by automated checks and a manual keyboard review. |

### 5.5 Maintainability and Quality (NFR-MAINT)

| ID | Requirement |
|----|-------------|
| NFR-MAINT-01 | Application code shall preserve separation among presentation/views, domain services, and data-access concerns, with dependencies directed inward through documented interfaces. |
| NFR-MAINT-02 | Automated unit tests shall cover the public behavior and error paths of `OCRService`, `CareerRecommendationEngine`, and `RAGService`. |
| NFR-MAINT-03 | CI shall report at least 80% statement coverage across the core service modules before release. |
| NFR-MAINT-04 | CI shall prevent acceptance of a change when required lint checks or automated tests fail. |
| NFR-MAINT-05 | Significant architecture decisions and their rationale shall be recorded in `docs/testing/DESIGN_AND_TESTING.md` or linked decision records. |

### 5.6 Portability and Deployment (NFR-DEP)

| ID | Requirement |
|----|-------------|
| NFR-DEP-01 | A developer following the documented clean-setup procedure shall be able to install dependencies, migrate the database, and start the application through `manage.py`. |
| NFR-DEP-02 | The supplied container image shall include Tesseract and shall start the web application without installing host-level Python or OCR dependencies. |
| NFR-DEP-03 | The release shall be deployed to an HTTPS-accessible PaaS endpoint and the URL shall be recorded in the README. |

### 5.7 Ethical and Compliance Attributes (NFR-ETH)

| ID | Requirement |
|----|-------------|
| NFR-ETH-01 | Every results view shall state that recommendations are advisory and are not official admission decisions. |
| NFR-ETH-02 | The matching engine shall use only grades and optional user-stated interests; it shall not use protected or demographic attributes. |
| NFR-ETH-03 | When retrieval succeeds, each RAG answer containing factual admissions or funding claims shall identify the supporting source document. |
| NFR-ETH-04 | Admissions and funding answers shall advise the user to verify current requirements with the relevant official institution or ECZ source. |

### 5.8 Standards and Policy Compliance (NFR-COMP)

| ID | Requirement |
|----|-------------|
| NFR-COMP-01 | The requirements baseline shall be reviewed using the requirement-quality and traceability practices defined in this SRS's ISO/IEC/IEEE 29148:2018 tailoring statement. |
| NFR-COMP-02 | The release UI shall be evaluated against the WCAG 2.1 Level AA criteria identified in NFR-USA-03. |
| NFR-COMP-03 | Third-party software and document sources included in the release shall have their license or permitted-use basis recorded in repository documentation. |

---

## 6. System Models

### 6.1 Context Diagram

```text
                 +-------------------+
                 | Student / Guardian|
                 | Teacher/Counselor |
                 +---------+---------+
                           |
                 Upload / Manual / Chat
                           |
                 +---------v----------+
                 | PathStep |
                 +----+-----+-----+---+
                      |     |     |
           Careers JSON  OCR   Documents+LLM
```

### 6.2 High-Level Use Cases

| Use case | Actor | Summary |
|----------|-------|---------|
| UC-01 Upload slip | Student | Upload image → review grades → match |
| UC-02 Enter grades | Student | Manual form → match |
| UC-03 View matches | Student/Guardian | Inspect careers and institutions |
| UC-04 Ask RAG | Student | Ask follow-up; receive cited answer |
| UC-05 Support learner | Teacher | Walk through same flows with students |
| UC-06 Health monitor | Ops | Check `/api/health` |

### 6.3 Primary Sequence - Manual Match then Chat

1. User submits grades via UI.  
2. API validates English + grade range.  
3. Engine scores careers; returns ranked matches.  
4. UI displays matches.  
5. User asks a chat question with grades/matches as context.  
6. RAG retrieves documents (if configured), generates answer + citations.  
7. UI displays answer; may persist chat in session store.

### 6.4 Logical Architecture

```text
Browser (Bootstrap UI)
        |
Django Views / URL routing
        |
Services: OCRService | CareerRecommendationEngine | RAGService
        |
Data: SQLite | zambian_careers.json | ChromaDB | OpenAI API
```

### 6.5 Detailed Use-Case Specifications

#### UC-01 - Upload Results Slip

- **Primary actor:** Student
- **Preconditions:** Application is available; the user has a supported results-slip file.
- **Trigger:** The user selects and submits a file.
- **Main flow:** Validate file → store temporarily → run OCR → parse subject/grade pairs → delete temporary file → display editable grades.
- **Alternates:** Unsupported/oversized file is rejected; unreadable content directs the user to manual entry; OCR outage leaves manual entry available.
- **Postconditions:** No temporary upload remains; extracted grades are available for review or no grades are accepted.
- **Requirements:** FR-OCR-01..07, NFR-SEC-03/09, NFR-REL-02.

#### UC-02 - Enter Grades and Receive Matches

- **Primary actor:** Student or counselor
- **Preconditions:** Career dataset is available.
- **Trigger:** The user submits one or more subject grades including English.
- **Main flow:** Validate values → normalize subject names → evaluate career rules → rank matches → display explainable results.
- **Alternates:** Missing/invalid grades produce field-level errors; no qualifying careers produces an empty-state explanation.
- **Postconditions:** The user sees ranked results or a clear no-match state.
- **Requirements:** FR-MAN-01..05, FR-MATCH-01..08, NFR-PERF-01.

#### UC-04 - Ask a Follow-up Question

- **Primary actor:** Student, guardian, or counselor
- **Preconditions:** The user has entered a non-empty question; RAG may be configured.
- **Trigger:** The user submits the question.
- **Main flow:** Validate question → add grades/matches context → retrieve approved chunks → generate constrained answer → return answer and citations.
- **Alternates:** If RAG is unconfigured, return a non-fatal availability message; if evidence is insufficient, decline to invent an answer and direct the user to an official source.
- **Postconditions:** Structured matching remains unchanged; the user receives a cited answer or a safe fallback.
- **Requirements:** FR-RAG-01..08, NFR-ETH-03/04, NFR-SEC-08.

---

## 7. Data Requirements

### 7.1 Career Record (JSON)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `career` | string | Yes | Career title |
| `career_field` | string | Yes | Sector (Health, Engineering, …) |
| `description` | string | Yes | Short summary |
| `required_subjects` | object | Yes | Subject → max acceptable ECZ grade |
| `subjects_required` | array | Yes | Subject names used for matching display |
| `interests` | array | No | Interest tags |
| `institutions` | array | Yes | Related Zambian institution short names |
| `minimum_grade` | string | Yes | Human-readable entry requirement |
| `scholarships` | array | No | Funding options |
| `helsb_eligible` | boolean | No | Whether the programme pathway is typically HELSB-supported |
| `salary_range_zmw` | string | No | Advisory monthly salary band in Zambian Kwacha |
| `salary_note` | string | No | Context for the salary band |

### 7.2 University Record (JSON)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Full institution name |
| `short_name` | string | Yes | Short label used in careers and HELSB form |
| `location` | string | Yes | Town/city |
| `type` | string | Yes | Public or Private |
| `focus` | array | No | Programme focus areas |
| `unirank_rank` | number/null | No | 2026 uniRank position |
| `edurank_rank` | number/null | No | 2026 EduRank position |
| `website` | string | No | Official institution website |
| `notes` | string | No | Short advisory note |

Sources metadata for rankings shall include name, year, URL, and methodology note for uniRank and EduRank.

### 7.3 Relational Entities (SQLite)

| Entity | Purpose | Key fields |
|--------|---------|------------|
| `UserSession` | Session identity | `session_id`, timestamps |
| `OCRUpload` | OCR audit | `filename`, `parsed_text`, `grades_json` |
| `CareerResult` | Stored matches | `career`, `score`, `institution` |
| `ChatHistory` | Chat audit | `role`, `message`, `citations_json` |

### 7.4 RAG Corpus

| Source type | Examples | Processing |
|-------------|---------|------------|
| Admission guides | UNZA, CBU, Mulungushi PDFs | Chunk → embed → store |
| Scholarships | Government bursary, HELSB summaries | Markdown/PDF ingest |
| Guidance notes | Subject–career mappings | Markdown ingest |

### 7.5 Data Integrity and Privacy Rules

- Career and university JSON are version-controlled and reviewable.  
- Ranking displays shall cite third-party sources and state that they are not official government league tables.  
- Uploaded files are temporary and shall be deleted according to FR-OCR-07 and NFR-SEC-09.  
- Chat and grades: session-scoped unless extended retention is explicitly added later.  
- No collection of national ID, phone, or demographic attributes in v1.  
- HELSB checker output and salary ranges are advisory only.  

---

## 8. Constraints, Assumptions, and Dependencies

### 8.1 Regulatory / Institutional Constraints

- System outputs are **guidance only**, not official ECZ or university decisions.  
- Content about admissions must point users to verify with institutions.

### 8.2 Technical Constraints

- Free-tier hosting may introduce cold starts that occasionally miss latency NFRs; such limitations shall be documented.  
- OCR accuracy depends on photo quality; manual entry is a mandatory fallback.  
- RAG quality depends on corpus completeness and LLM availability.

### 8.3 Project Constraints

| Deliverable | Requirement |
|-------------|-------------|
| GitHub repository | Documented code |
| Agile board | Linked from README |
| Design & testing document | Architecture + testing evidence |
| Deployed URL | HTTPS link for web app |
| Demo video | 15–20 minutes; presenter on camera |

### 8.4 Business Rules

| ID | Rule |
|----|------|
| BR-01 | On the ECZ scale used by this project, a lower numeric grade is better; grade 1 is best and grade 9 is fail. |
| BR-02 | A subject requirement is met when the student's numeric grade is less than or equal to the career's configured maximum grade. |
| BR-03 | Structured career rules are authoritative for eligibility; generated text shall not reverse a rule-engine outcome. |
| BR-04 | Career and institutional guidance is advisory and shall not be represented as an official offer or admission decision. |
| BR-05 | A career-data change requires source review and Product Owner approval before release. |

---

## 9. Verification, Validation, and Acceptance

### 9.1 Verification Methods

| Method | Meaning in this project |
|--------|-------------------------|
| **Test (T)** | Execute automated or manual tests with controlled inputs and compare observed results with stated acceptance criteria. |
| **Demonstration (D)** | Operate the system in a realistic workflow and observe successful behavior without exhaustive measurement. |
| **Inspection (I)** | Review code, configuration, documents, UI, data, or deployment settings without executing the feature. |
| **Analysis (A)** | Evaluate measurements, logs, calculations, models, coverage reports, or threat-analysis evidence. |

Every approved requirement shall have at least one verification method and shall trace to evidence in the design and testing document or test suite.

### 9.2 Functional Verification Plan

| Requirement group | Primary method | Planned evidence |
|-------------------|----------------|------------------|
| FR-UI-* | D, I | Responsive UI walkthrough, accessibility review, screenshots |
| FR-OCR-* | T, D | Upload integration tests; labeled OCR sample report; cleanup test |
| FR-MAN-* | T | Valid/invalid API and browser-form tests |
| FR-MATCH-* | T, A | Unit tests; labeled profile evaluation; latency report |
| FR-CAT-* | T, I | API tests; career dataset inventory |
| FR-RAG-* | T, D, A | Mocked integration tests; grounded-answer dataset; citation/hallucination review |
| FR-SES-* | T, I | Session isolation and persistence tests; schema inspection |
| FR-OPS-* | T, I, D | Health test, CI run, clean setup, public deployment demonstration |

### 9.3 Quality Requirement Verification Plan

| Requirement group | Primary method | Acceptance evidence |
|-------------------|----------------|---------------------|
| NFR-PERF-* | T, A | Timestamped benchmark/load-test report with environment and sample size |
| NFR-REL-* | T, A | Failure-injection tests; uptime/health records |
| NFR-SEC-* | T, I, A | Upload-security tests, secret scan, CSRF review, rate-limit test, threat review |
| NFR-USA-* | T, D, I | Automated accessibility report and manual keyboard checklist |
| NFR-MAINT-* | T, I | CI result, coverage report, architecture review |
| NFR-DEP-* | D, I | Clean local setup and container/deployment run |
| NFR-ETH-* | T, I, A | UI inspection, input-feature inspection, RAG factuality/citation review |
| NFR-COMP-* | I, A | Requirements review, accessibility evidence, license/source inventory |

### 9.4 Evaluation Metrics

| Area | Metric | Target |
|------|--------|--------|
| OCR | Grade extraction accuracy | ≥ 95% on labeled set |
| OCR | Character Error Rate | ≤ 5% |
| Matching | Top-5 accuracy on labeled profiles | ≥ 90% |
| Matching | Precision@5 | ≥ 80% |
| Matching | Medicine / Engineering / Business tracks | All pass Product Owner review |
| RAG | Citation accuracy (manual sample) | ≥ 95% |
| RAG | Answers contradicting rule engine | < 5% |
| Tests | Coverage on core services | ≥ 80% |

Metric procedures, datasets, sample sizes, actual results, deviations, and limitations shall be recorded in `docs/testing/DESIGN_AND_TESTING.md`. A target is not considered verified until objective evidence is recorded.

### 9.5 Validation with Stakeholders

Validation determines whether the implemented system solves the stated stakeholder problem (“the right system”), not only whether individual requirements were implemented correctly.

| Validation activity | Participants | Exit criterion |
|---------------------|--------------|----------------|
| Workflow review | Product Owner, student representative or proxy | Upload/manual → match → chat workflow is understandable and useful |
| Recommendation review | Product Owner / counselor proxy | Medicine, engineering, and business profiles produce plausible top-five results |
| Trust and safety review | Product Owner, QA | Advisory language, citations, fallback behavior, and privacy treatment are acceptable |
| Sprint demonstration | Entire team | Planned stories demonstrated and accepted or returned with documented feedback |
| Final acceptance demonstration | Team and stakeholders | Must requirements demonstrated on the release candidate |

### 9.6 Product Acceptance Criteria

The product is accepted for submission when:

1. Every Must requirement has status **Verified**, or has an approved deviation naming impact, owner, and remediation date.
2. All release-blocking automated tests and lint checks pass on the tagged release candidate.
3. The Product Owner approves the end-to-end demonstration on the deployed HTTPS application.
4. Actual evaluation metrics and known limitations are recorded in the design/testing document.
5. No open Critical or High security defect remains without explicit documented acceptance.
6. Deliverables are complete: repository, agile board, SRS, design/testing evidence, deployed link, and final demonstration.

### 9.7 Requirement Prioritization Summary

| Priority | Meaning |
|----------|---------|
| **Must** | Required for “working deliverable” |
| **Should** | Strongly expected; ship in Sprint 2–3 if capacity |
| **Could** | Nice to have; defer if timeboxed |

---

## 10. Requirements Traceability and Management

### 10.1 Stakeholder Need Traceability Matrix

| Need | Derived software requirements | Validation / evidence |
|------|-------------------------------|-----------------------|
| SN-01 Simple grade input | FR-UI-01/02, FR-OCR-01..07, FR-MAN-01..05, NFR-USA-01..03 | UC-01/02 demonstration; OCR and form tests |
| SN-02 Explainable career options | FR-MATCH-01..08, FR-CAT-01..03 | Labeled profile tests; results-view inspection |
| SN-03 Trustworthy follow-up guidance | FR-RAG-01..08, NFR-ETH-01/03/04 | Grounded-answer and citation evaluation |
| SN-04 Repeatable counselor workflow | FR-SES-01..03, FR-UI-01..03 | Session-isolation and workflow demonstration |
| SN-05 Deterministic, auditable eligibility | FR-MATCH-01..08, FR-RAG-05, NFR-ETH-02 | Rule-engine tests; JSON review; contradiction metric |
| SN-06 Maintainable and deployable product | FR-OPS-01..04, NFR-MAINT-01..05, NFR-DEP-01..03 | CI, coverage, setup, container, deployment evidence |
| SN-07 Submission evidence | FR-OPS-02..04, NFR-MAINT-04/05 | Repository and deliverables inspection |
| SN-08 Privacy and safe upload handling | FR-OCR-02/03/07, NFR-SEC-03/09 | Rejection and cleanup tests; security inspection |

### 10.2 Requirement-to-Design Allocation

| Requirement group | Design element | Code/data location |
|-------------------|----------------|--------------------|
| FR-UI-* | Presentation layer | `backend/templates/`, `backend/static/` |
| FR-OCR-* | OCR service and upload endpoint | `career_guidance/services/ocr_service.py`, `career_guidance/views.py` |
| FR-MAN-* | Validation/orchestration | `career_guidance/views.py`, frontend form |
| FR-MATCH-* | Recommendation service | `career_guidance/services/career_engine.py` |
| FR-CAT-* | Career repository/API | `career_guidance/services/career_data.py`, `data/zambian_careers.json` |
| FR-RAG-* | Retrieval/generation service | `career_guidance/services/rag_service.py`, `scripts/ingest_documents.py` |
| FR-SES-* | Session and persistence model | `career_guidance/models.py`, SQLite |
| FR-OPS-* | Routes, CI, deployment | URL configuration, `.github/workflows/`, Docker files |

### 10.3 Requirement Status and Ownership Baseline

| Group | Owner | Initial status | Source |
|-------|-------|----------------|--------|
| FR-UI | Frontend engineer | Proposed | SN-01, SN-04 |
| FR-OCR | Backend engineer | Proposed | SN-01, SN-08 |
| FR-MAN | Backend + frontend | Proposed | SN-01 |
| FR-MATCH | Product Owner + backend | Proposed | SN-02, SN-05 |
| FR-CAT | Product Owner | Proposed | SN-02, project scope |
| FR-RAG | Backend / AI engineer | Proposed | SN-03, SN-05 |
| FR-SES | Backend engineer | Proposed | SN-04, SN-08 |
| FR-OPS | DevOps / QA | Proposed | SN-06, SN-07 |
| NFR-PERF / REL | DevOps / QA | Proposed | Project success criteria |
| NFR-SEC / ETH | Product Owner + backend | Proposed | SN-03, SN-05, SN-08 |
| NFR-USA | Frontend + QA | Proposed | SN-01, SN-04 |
| NFR-MAINT / DEP | DevOps / QA | Proposed | SN-06, SN-07 |
| NFR-COMP | Product Owner + QA | Proposed | SN-06, SN-07, standards constraints |

Implementation and verification status shall be updated from objective repository and test evidence; writing code alone does not change a requirement to **Verified**.

### 10.4 Change and Configuration Management

1. A proposed requirement change shall identify affected requirement IDs and rationale.
2. The team shall assess effects on design, code, data, tests, security, schedule, cost, and stakeholder needs.
3. The Product Owner shall approve scope or priority changes; technical owners shall approve feasibility.
4. Approved changes shall update this SRS, affected backlog items, traceability, tests, and revision history in the same change set where practicable.
5. Deleted requirements shall be marked **Retired**; their IDs shall not be reassigned.
6. The release baseline shall be identified by a Git tag or commit hash and linked in the design/testing report.

### 10.5 Requirement Review Checklist

Before approval, each requirement shall be reviewed for:

- unique identification and traceability to a source;
- necessity and alignment with a stakeholder need;
- one principal obligation per statement;
- clear subject, action, object, conditions, and measurable bounds;
- freedom from vague terms such as “fast,” “user-friendly,” or “where possible” unless operationally defined;
- feasibility within technology, budget, schedule, and team constraints;
- consistency with other requirements and the defined system boundary;
- a practical verification method and objective pass/fail criterion.

### 10.6 TBD and TBR Management

| ID | Type | Item | Owner | Resolution criterion / due point |
|----|------|------|-------|----------------------------------|
| TBD-01 | Closed | Production hosting provider and URL | DevOps | Render: https://pathpilot-6m5x.onrender.com/ |
| TBD-02 | TBD | Exact rate-limit thresholds | Backend / DevOps | Residual gap - no limiter on free-tier Render |
| TBD-03 | Closed | Approved RAG corpus inventory and source dates | Product Owner | 15 Markdown files in `data/documents/`; listed in the design doc |
| TBD-04 | Closed | Representative OCR labeled dataset | QA | 12 synthetic transcripts in `ocr_eval_set.json` plus anonymized sample slips |
| TBR-01 | TBR | Feasibility of 200 concurrent sessions on free tier | DevOps | Resolve through NFR-PERF-04 load test |
| TBR-02 | TBR | 99% availability under selected free tier | DevOps | Resolve through provider terms and seven-day monitoring |

---

## 11. Supporting Information and Appendices

### Appendix A - Requirement ID Index

| Prefix | Area |
|--------|------|
| FR-UI | User interface / landing / theme / policies |
| FR-OCR | OCR upload |
| FR-MAN | Manual entry / interests |
| FR-MATCH | Matching engine / ECZ summary / enriched cards |
| FR-CAT | Catalog APIs |
| FR-UNI | University rankings |
| FR-HELSB | HELSB eligibility checker |
| FR-RAG | RAG chat |
| FR-SES | Session persistence |
| FR-OPS | Operations / CI / deploy |
| NFR-PERF | Performance |
| NFR-REL | Reliability |
| NFR-SEC | Security |
| NFR-USA | Usability |
| NFR-MAINT | Maintainability |
| NFR-DEP | Deployment |
| NFR-ETH | Ethics |
| NFR-COMP | Standards and policy compliance |

### Appendix B - Sample End-to-End Scenario

#### Scenario: Medicine-track student explores scholarships

1. Student opens landing page (FR-UI-01).  
2. Enters English 1, Math 2, Biology 1, Chemistry 1, Physics 2 (FR-MAN-*).  
3. Receives matches including Medical Doctor / Clinical Officer (FR-MATCH-*).  
4. Asks: “What scholarships can I apply for at UNZA?” (FR-RAG-*).  
5. Receives cited answer that does not claim eligibility beyond matches (FR-RAG-05, NFR-ETH-*).  

### Appendix C - Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | July 2026 | Project team | Initial full SRS baseline from project plan and Sprint 1 scaffold |
| 2.0 | July 2026 | Project team | Tailored to ISO/IEC/IEEE 29148:2018; added stakeholder needs, operational concept, requirement conventions and attributes, allocation, measurable quality requirements, verification/validation, traceability, change control, review criteria, and TBD/TBR management |
| 2.1 | 26 July 2026 | Project team | Documented implemented capabilities: ECZ points summary, interest chips, enriched match cards (strength/salary/HELSB/uni links), university rankings (uniRank/EduRank), HELSB checker, floating chat panel, dark mode, policy pages, and updated API/data contracts |
| 2.2 | Sprint 3 close | Project team | Closed hosting/corpus/OCR-dataset TBDs; OpenAI optional; user docs point at UML, sprint_notes, and sample slips |

### Appendix D - Open Items

| Item | Owner | Target |
|------|-------|--------|
| Expand careers to 30+ | Product Owner | Done |
| Finalize RAG corpus inventory | Backend | Done - 15 Markdown files |
| Production rate limits | DevOps | Open - residual gap |
| Measured metric actuals in design doc | QA | Done - `DESIGN_AND_TESTING.md` §11.5 |
| Public deploy URL + Trello link in README | Team | Done: https://pathpilot-6m5x.onrender.com/ · https://trello.com/b/IcSMVRZG/pathpilot |
| 15–20 min presentation | Team | Done - https://drive.google.com/file/d/1RJ_K04syoyEovT6l7X9FNwx_ZYI8dnxE/view?usp=sharing |

### Appendix E - Standards Tailoring Statement

This document includes the ISO/IEC/IEEE 29148:2018 SRS content applicable to this software-only, two-person academic project: purpose, scope, product perspective and functions, user characteristics, limitations, assumptions/dependencies, allocation, interfaces, functional requirements, performance and quality attributes, design constraints, verification, and supporting information.

Separate Business Requirements, Stakeholder Requirements, System Requirements, and Operational Concept specifications are not maintained as independent information items. Their relevant content is intentionally consolidated into Sections 1, 2, 6, and 10 of this SRS to avoid unnecessary duplication. Organizational process audits and formal conformity assessment are outside the project scope.

### Appendix F - Requirement Statement Template

Use this template for new requirements:

> **[ID]** When **[condition]**, the **[system/component]** shall **[single required action]** within **[measurable bound]**.  
> **Source:** [Need/constraint] · **Rationale:** [Why] · **Priority:** [Must/Should/Could] · **Owner:** [Role] · **Verification:** [T/D/I/A]

---

End of Software Requirements Specification - PathStep v2.1
