FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000
# Needs BRIDGE_SECRET, GHL_TOKEN, GHL_LOCATION_ID and the pipeline and field ids (see .env.example)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
