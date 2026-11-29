FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY . .

# Build-time collectstatic (WhiteNoise serves STATIC_ROOT)
RUN SECRET_KEY=build-time-only \
    DEBUG=False \
    ALLOWED_HOSTS=* \
    python manage.py collectstatic --noinput

EXPOSE 10000

# Render injects $PORT; migrate on each start for free/ephemeral disks
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn career_guidance_project.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 2 --timeout 120"]
