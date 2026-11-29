#!/usr/bin/env python
"""
Parse PDF/Markdown/HTML/text into chunks and upsert the local Chroma store.

Usage:
    python scripts/ingest_documents.py
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "career_guidance_project.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402

from career_guidance.services.rag_ingest import ingest_directory  # noqa: E402
from career_guidance.services.rag_metadata import serialize_chunk  # noqa: E402
from career_guidance.services.rag_store import upsert_chunks  # noqa: E402


def main() -> int:
    docs_dir = Path(settings.DOCUMENTS_DIR)
    if not docs_dir.exists():
        print(f"Documents directory not found: {docs_dir}")
        return 1

    chunks = ingest_directory(docs_dir)
    if not chunks:
        print(f"No documents found in {docs_dir}. Add PDF, Markdown, HTML, or text files.")
        return 0

    payload = [serialize_chunk(chunk) for chunk in chunks]
    index_path = Path(settings.DATA_DIR) / "rag_index.json"
    index_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    stored = upsert_chunks(chunks)
    titles = sorted({chunk.title for chunk in chunks})
    print(f"Parsed {len(chunks)} chunk(s) from {docs_dir}")
    print(f"Wrote {index_path}")
    print(f"Upserted {stored} chunk(s) into Chroma at {settings.CHROMA_DIR}")
    for title in titles:
        print(f" - {title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
