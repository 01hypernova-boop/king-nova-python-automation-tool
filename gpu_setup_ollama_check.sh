#!/bin/bash
set -e

# Check if ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "Ollama not found, installing..."
    curl -fsSL https://ollama.ai/install.sh | sh
else
    echo "Ollama already installed."
fi

# Check if qwen2.5:72b is already pulled
if ollama list | grep -q 'qwen2.5:72b'; then
    echo "qwen2.5:72b model already pulled."
else
    echo "Pulling qwen2.5:72b model (47GB, may take 15-20 minutes)..."
    ollama pull qwen2.5:72b
fi

echo "Ollama and model setup complete."
ollama list
