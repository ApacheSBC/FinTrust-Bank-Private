FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 FINTRUST_DB_DIR=/data
RUN groupadd --system --gid 10001 fintrust \
    && useradd --system --uid 10001 --gid fintrust --no-create-home fintrust \
    && mkdir -p /data/instance \
    && chown -R fintrust:fintrust /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
COPY scripts/ ./scripts/
USER 10001:10001
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2).close()"]
CMD ["gunicorn", "--workers", "1", "--bind", "0.0.0.0:5000", "app.app:create_app()"]
