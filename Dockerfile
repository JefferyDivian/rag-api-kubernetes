FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi uvicorn chromadb ollama
COPY app.py embed.py profile.txt ./
EXPOSE 8000
CMD ["sh", "-c", "python embed.py && uvicorn app:app --host 0.0.0.0 --port 8000"]