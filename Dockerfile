FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose port required by Hugging Face Spaces
EXPOSE 7860

# Launch via server.app so both app:app and server.app:app are valid entry points.
# The server/app.py re-exports the root app, so behaviour is identical.
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "7860"]

# cache-bust-20260411225400
