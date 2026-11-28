FROM node:22-bookworm-slim AS math
WORKDIR /assets
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 ffmpeg fonts-noto-core \
 && python -m playwright install --with-deps chromium --only-shell \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home studio && mkdir -p /app/data/uploads && chown -R studio:studio /app/data
COPY --from=math /assets/node_modules/katex/dist /app/frontend/node_modules/katex/dist
COPY backend/app ./app
ENV DATABASE_PATH=/app/data/lecturelens.db UPLOAD_DIR=/app/data/uploads
USER studio
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --no-access-log"]
