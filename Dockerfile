# SOC Operations Dashboard
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY tools/ tools/
COPY templates/ templates/
COPY static/ static/

# The database is created and seeded on first start. Mount a volume at
# /app/data and set DB_PATH if you want the data to survive restarts.
ENV FLASK_APP=app.py
ENV HOST=0.0.0.0
EXPOSE 5000

CMD ["python", "app.py"]
