# ── Stage 1: deps ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

COPY app/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime ──────────────────────────────────────────────────────────
FROM python:3.12-slim

# Create a non-root user with a fixed UID (matches docker-compose user: "1000:1000")
RUN useradd -u 1000 -m -s /bin/sh appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY app/ .

# Ensure log directory exists and is writable by appuser
RUN mkdir -p /app/logs && chown -R appuser:appuser /app

# Drop to non-root
USER appuser

EXPOSE 3000

# Lightweight healthcheck baked into the image
HEALTHCHECK --interval=5s --timeout=3s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/healthz')" || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "3000", "--no-access-log"]

