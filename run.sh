#!/bin/bash
# ──────────────────────────────────────────────────────────────────────────────
# AI Data Analyst — One-Command Startup
# Usage: bash run.sh
# ──────────────────────────────────────────────────────────────────────────────

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"&& pwd)"
cd "$PROJECT_DIR"

echo ""
echo "AI Data Analyst — Startup"
echo "─────────────────────────────"

# ── 1. Check .env ──────────────────────────────────────────────────────────────
if [ ! -f ".env"]; then
  echo "️ No .env file found. Copying from .env.example ..."
  cp .env.example .env
  echo "️ Please edit .env and add your GROQ_API_KEY and MYSQL_PASSWORD, then re-run."
  exit 1
fi

# ── 2. Install dependencies ────────────────────────────────────────────────────
echo "Installing dependencies ..."
pip install -q -r requirements.txt

# ── 3. Load sample data into MySQL ────────────────────────────────────────────
echo "️ Loading sample data into MySQL ..."
echo "  (runs sample_data.py — safe to re-run, it drops & recreates tables)"
python database/sample_data.py

# ── 4. Start API server (background) ──────────────────────────────────────────
echo "Starting FastAPI + Groq (llama-3.3-70b) backend on http://localhost:8000 ..."
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!
echo " API PID: $API_PID"

sleep 3

# ── 5. Start Streamlit frontend ────────────────────────────────────────────────
echo "️ Starting Streamlit UI on http://localhost:8501 ..."
echo ""
echo "─────────────────────────────────────────────────────────"
echo "API Docs: http://localhost:8000/docs"
echo "UI:    http://localhost:8501"
echo "Press Ctrl+C to stop both services."
echo "─────────────────────────────────────────────────────────"
echo ""

trap "kill $API_PID 2>/dev/null; echo ' Stopped.'"EXIT

python -m streamlit run frontend/streamlit_app.py \
  --server.port 8501 \
  --server.headless true \
  --theme.base dark
