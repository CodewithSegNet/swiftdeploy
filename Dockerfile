FROM python:3.12-alpine
 
# Create a non-root user with fixed UID (matches docker-compose user: "1000:1000")
RUN adduser -u 1000 -D -s /bin/sh appuser
 
# Build deps needed by some pip packages
RUN apk add --no-cache gcc musl-dev libffi-dev
 
WORKDIR /app
 
# Install dependencies
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
 
# Copy application source
COPY app/ .
 
# Ensure log directory exists and is writable by appuser
RUN mkdir -p /app/logs && chown -R appuser:appuser /app
 
# Drop to non-root
USER appuser
 
EXPOSE 3000
 
# Healthcheck using python stdlib (no curl needed)
HEALTHCHECK --interval=5s --timeout=3s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/healthz')" || exit 1
 
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "3000", "--no-access-log"]
 
