FROM python:3.11-slim

# Prevent Python from creating .pyc files
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Ollama configuration
ENV OLLAMA_HOST=0.0.0.0:11434
ENV OLLAMA_MODELS=/data/ollama

# Persistent application data
ENV DATABASE_PATH=/app/data/learner.db

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    procps \
    sqlite3 \
    zstd \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Copy requirements first for Docker layer caching
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Make startup script executable
RUN chmod +x start.sh

EXPOSE 10000

CMD ["./start.sh"]