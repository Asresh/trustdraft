# TrustDraft backend — FastAPI + Uvicorn
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code + demo data.
COPY app ./app
COPY data ./data

EXPOSE 8000

# The SQLite DB lives in ./data (mounted as a volume in docker-compose) so it
# survives container restarts. The AI key is injected via the environment.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
