# SOC Operations Dashboard
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY tools/ tools/
COPY templates/ templates/
COPY static/ static/

# The database is created and seeded on first start. To keep it across
# restarts, mount a volume at /app/data and set DB_PATH, for example:
#   docker run -v soc-data:/app/data -e DB_PATH=/app/data/alerts.db -p 5000:5000 soc-dashboard
ENV HOST=0.0.0.0
EXPOSE 5000

CMD ["python", "app.py"]
