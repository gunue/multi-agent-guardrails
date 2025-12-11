#!/bin/bash

# Multi-Agent FastAPI Application - Development Server

echo "🚀 Starting Multi-Agent Observability System..."
echo "==========================================="

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    exit 1
fi

# Check if OPENAI_API_KEY is set to placeholder
if grep -q "your_openai_api_key_here" .env; then
    echo "⚠️  Warning: OPENAI_API_KEY is set to placeholder"
    echo "   Please update .env with your actual OpenAI API key"
    exit 1
fi

# Run database setup if database doesn't exist
if [ ! -f data/sample_data.db ]; then
    echo "📊 Initializing database..."
    uv run python scripts/setup_database.py
    echo ""
fi

# Start FastAPI with hot reload
echo "✓ Database ready"
echo "✓ Starting FastAPI server on http://localhost:8000"
echo "✓ API Docs available at http://localhost:8000/docs"
echo "✓ Langfuse UI: Check your configured Langfuse URL"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
