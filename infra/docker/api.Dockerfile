FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY knowledge_base/ /app/knowledge_base/
RUN useradd -r app && mkdir -p storage /app/data && chown -R app storage /app/data
ENV TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata
USER app
CMD ["sh", "-c", "alembic upgrade head && python -m app.ai.ingest /app/knowledge_base/documents && uvicorn app.main:app --host 0.0.0.0 --port 8010"]
