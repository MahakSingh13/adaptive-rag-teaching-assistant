#!/bin/bash

set -e

echo "========================================"
echo "Starting Adaptive AI Teaching Assistant"
echo "========================================"

echo "Starting Ollama..."

ollama serve > /tmp/ollama.log 2>&1 &

OLLAMA_PID=$!

echo "Waiting for Ollama..."

for i in {1..60}; do
    if curl -s http://127.0.0.1:11434/api/tags > /dev/null; then
        echo "Ollama is ready."
        break
    fi

    sleep 2
done

echo "Checking Llama 3.2 model..."

if ! ollama list | grep -q "llama3.2:3b"; then
    echo "Downloading llama3.2:3b..."
    ollama pull llama3.2:3b
else
    echo "llama3.2:3b already exists."
fi

echo "Starting Streamlit..."

exec streamlit run app.py \
    --server.address=0.0.0.0 \
    --server.port=${PORT:-10000} \
    --server.headless=true