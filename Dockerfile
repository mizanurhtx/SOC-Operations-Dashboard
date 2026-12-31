# SOC Operations Dashboard
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY tools/ tools/
COPY templates/ templates/
COPY static/ static/

RUN useradd --create-home dashboard && mkdir /app/data && chown dashboard:dashboard /app/data
USER dashboard
ENV HOST=0.0.0.0 DB_PATH=/app/data/alerts.db
EXPOSE 5000
HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/healthz', timeout=3)"
CMD ["python", "app.py"]
