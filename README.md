# PathStep

Advisory career guidance for Zambian secondary school learners. PathStep matches ECZ Grade 12 results to Zambian careers, compares universities, checks HELSB loan readiness, and answers follow-up questions in a chat panel grounded in curated documents.

Recommendations are advisory. Always verify with institutions and HELSB.

## Features

- **Results input:** upload an ECZ results slip (PDF or photo, read with `pypdf` and Tesseract OCR) or enter grades manually. Parsed grades can be reviewed and edited before matching.
- **Career matching:** a deterministic rule engine matches grades and interest tags to careers, with strength, salary band, HELSB and university links.
- **Universities and rankings:** browse Zambian universities and rankings.
- **HELSB checker:** quick student-loan readiness check.
- **RAG chat:** retrieval-augmented answers with citations from the local document corpus. Works without an API key (extractive answers); an OpenAI or OpenRouter key adds answer rewriting.
- **PDF report:** download a career match report.
- **Light and dark theme**, plus privacy, terms and disclaimer pages.

## Tech stack

- Python 3.12, Django 5, Django REST framework
- Tesseract OCR (`pytesseract`, Pillow), `pypdf`, ReportLab
- ChromaDB and LangChain for retrieval, optional OpenAI-compatible LLM
- Bootstrap 5 and vanilla JavaScript front end, served with WhiteNoise
- SQLite, Gunicorn, Docker, Render Blueprint
- pytest and Ruff, run in GitHub Actions

## Getting started

### Prerequisites

- Python 3.12
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) installed and on your `PATH` (needed for photo uploads)

### Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

cp .env.example .env             # then edit values (see below)
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000.

### Configuration

Settings are read from `.env` (see [.env.example](.env.example)).

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret key (change in production) |
| `DEBUG` | `True` for local development |
| `ALLOWED_HOSTS` | Comma-separated host list |
| `OPENAI_API_KEY` | Optional. Enables LLM answer rewriting (OpenRouter `sk-or-` keys also work) |
| `OPENAI_MODEL`, `EMBEDDING_MODEL`, `OPENAI_BASE_URL` | Optional model and endpoint overrides |
| `DATABASE_URL` | Optional. Leave unset to use SQLite |

### Run with Docker

```bash
docker compose up --build
```

The app is served on http://localhost:5000.

## Project layout

```text
backend/              Templates, static assets (CSS, JS, images), requirements
career_guidance/      Django app: views, services (OCR, matching, RAG), tests
career_guidance_project/  Django project settings and URLs
data/                 Careers, universities, RAG documents and evaluation sets
docs/                 SRS, project plan, design and testing, sprint notes, deploy guide
scripts/              Ingestion, evaluation and smoke-test scripts
```

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Service and RAG status |
| GET | `/api/careers` | Career list |
| GET | `/api/subjects` | Subject list |
| GET | `/api/universities` | University list |
| POST | `/api/upload` | Upload a results slip for OCR |
| POST | `/api/manual-entry` | Submit grades and get career matches |
| POST | `/api/helsb-check` | HELSB readiness check |
| POST | `/api/chat` | Ask a question (RAG chat) |
| GET | `/api/report` | Download the career match report (PDF) |

## Testing and quality

```bash
pytest --cov=career_guidance/services --cov-fail-under=80
ruff check career_guidance career_guidance_project scripts manage.py
```

CI runs both on every push and pull request to `main` (see [ci.yml](.github/workflows/ci.yml)).

### Scripts

| Script | Purpose |
|--------|---------|
| `python scripts/ingest_documents.py` | Rebuild the local Chroma index from `data/documents/` |
| `python scripts/run_ocr_eval.py` | OCR accuracy, character error rate and latency |
| `python scripts/run_matching_eval.py` | Top-5 accuracy, Precision@5 and latency |
| `python scripts/run_rag_eval.py` | Groundedness, citations, hit rate and latency |
| `python scripts/frontend_smoke.py` | Smoke test against a running server |

Sample ECZ slips for trying the upload flow are in [docs/sample_ecz_results/](docs/sample_ecz_results/).

## Deployment

The repo includes a Render Blueprint ([render.yaml](render.yaml)) that builds the [Dockerfile](Dockerfile) as a web service with SQLite. Auto deploy is off, so deploy manually from the Render dashboard. See [docs/deploy_/RENDER_DEPLOY.md](docs/deploy_/RENDER_DEPLOY.md).

Free-tier disks are ephemeral, so the SQLite database may reset on redeploy. Careers and universities load from JSON files, not the database.

## Documentation

- [Software requirements specification](docs/srs/SRS.md)
- [Project plan](docs/project-mgt/PROJECT_PLAN.md) and [progress](docs/project-mgt/PROGRESS.md)
- [Architecture and UML](docs/architecture/UML_AND_ARCHITECTURE.md)
- [Design and testing](docs/testing/DESIGN_AND_TESTING.md)
- [User stories](docs/user-stories/USER_STORY_SHEET.md)
- [Sprint notes](docs/sprints/sprint_notes.md)
- [AI tooling](docs/ai-tooling/AI_TOOLING.md)

## License

See [LICENSE](LICENSE).
