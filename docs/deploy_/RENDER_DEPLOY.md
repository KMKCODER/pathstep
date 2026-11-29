# Deploy PathStep to Render (Blueprint + SQLite)

This guide uses the Blueprint in [`render.yaml`](../../render.yaml): a **Docker** web service with **SQLite** (no managed Postgres).

## Before you start

1. Push the latest code (including `render.yaml` and `Dockerfile`) to GitHub.
2. Create a [Render](https://render.com) account and connect GitHub.

### SQLite on Render (important)

- Free web services use an **ephemeral** filesystem.
- `db.sqlite3` is created on boot via migrations and **may reset** on redeploy or idle spin-down.
- That is fine for demos: careers/universities load from JSON files, not the DB.
- Session rows in SQLite are disposable.

## Deploy with Blueprint

1. Open [https://dashboard.render.com](https://dashboard.render.com).
2. Click **New** → **Blueprint**.
3. Select the **`smart_career_guide`** repository (branch usually `main`).
4. Render should detect `render.yaml`. Review:
   - **Web service:** `pathstep` (Docker, free plan)
   - **No database service** (SQLite inside the container)
5. Click **Apply**.
6. Wait for the first Docker build (several minutes - Tesseract + Python deps).
7. When the service is **Live**, open the service URL. Current deploy: https://pathpilot-6m5x.onrender.com/
8. Health check: `https://YOUR-SERVICE.onrender.com/api/health`  
   Expected: `status` is `ok`, `service` is `pathstep`, plus a `rag` object (`corpus`, `chroma`, `llm_configured`).

## Optional: OpenAI for RAG chat

1. Render dashboard → **pathstep** → **Environment**.
2. Set `OPENAI_API_KEY` (Blueprint leaves this for you to fill in).
3. Save / redeploy.

Core matching, OCR, rankings, HELSB, PDF report, and extractive RAG work **without** OpenAI. Anonymized sample slips for the upload demo are in [`docs/sample_ecz_results/`](../sample_ecz_results/README.md).

## After deploy

1. Put the public URL in root [`README.md`](../../README.md) under **Project Links → Deployed app**.
2. Free web services **spin down** after idle time; the first request may take ~30–60s.

## Local check before pushing

```bash
pip install -r backend/requirements.txt
python manage.py check
python manage.py collectstatic --noinput
python -m pytest career_guidance/tests/ -q
```

## Troubleshooting

| Symptom | Likely fix |
|---------|------------|
| Build fails on `collectstatic` | Ensure `backend/static/` is in the image |
| App crashes on boot | Logs → migrate runs in Docker `CMD`; check `SECRET_KEY` / `DEBUG=false` |
| 400 CSRF on forms | Confirm `RENDER_EXTERNAL_URL` is present (Render sets this) |
| Static CSS/JS missing | WhiteNoise serves `STATIC_ROOT` |
| Health check fails | Retry `/api/health` after cold start |
| Data “lost” after redeploy | Expected with SQLite on free tier; JSON career data is unaffected |

## What the Blueprint configures

- **Docker** build from repo root `Dockerfile` (includes Tesseract OCR)
- Generated **`SECRET_KEY`**
- **`DEBUG=false`**, SSL redirect, `.onrender.com` hosts
- **SQLite** (no `DATABASE_URL`)
- Health check: **`GET /api/health`**
- Start command: migrate + gunicorn on `$PORT`
