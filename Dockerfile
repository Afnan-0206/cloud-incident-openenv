FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Required configuration for Hugging Face Spaces port binding
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "7860"]
