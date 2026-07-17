#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "╔══════════════════════════════════════════════╗"
echo "║  Semantic Talent Match Engine — Local Start  ║"
echo "╚══════════════════════════════════════════════╝"

# ── Environment ──────────────────────────────────────────────
if [ -f backend/.env ]; then
    echo "[1/5] Loading environment from backend/.env"
    export $(grep -v '^\s*#' backend/.env | xargs)
else
    echo "[1/5] No .env file — using defaults"
fi

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
LOG_LEVEL="${LOG_LEVEL:-info}"

# ── Check deps ──────────────────────────────────────────────
echo "[2/5] Checking dependencies…"

if ! command -v uv &>/dev/null; then
    echo "  ERROR: uv not found. Install it: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

if [ ! -d backend/.venv ]; then
    echo "  Creating virtual environment…"
    cd backend && uv sync && cd "$ROOT"
fi

if ! command -v node &>/dev/null; then
    echo "  WARNING: node not found — frontend won't start"
    SKIP_FRONTEND=true
else
    if [ ! -d frontend/node_modules ]; then
        echo "  Installing frontend deps…"
        cd frontend && npm install && cd "$ROOT"
    fi
    SKIP_FRONTEND=false
fi

# ── Build index ──────────────────────────────────────────────
echo "[3/5] Checking FAISS index…"

if [ ! -f backend/data/processed/resumes.index ]; then
    echo "  Building FAISS index (first run)…"
    mkdir -p backend/data/processed
    cd backend && uv run python ../scripts/build_index.py && cd "$ROOT"
    echo "  Index built."
else
    echo "  Index exists — skipping build"
fi

# ── Start backend ───────────────────────────────────────────
echo "[4/5] Starting backend on port $BACKEND_PORT…"

cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" --log-level "$LOG_LEVEL" &
BACKEND_PID=$!
cd "$ROOT"

# Wait for backend health
echo -n "  Waiting for backend…"
for i in $(seq 1 30); do
    if curl -s "http://localhost:$BACKEND_PORT/health" >/dev/null 2>&1; then
        echo " ready ($((i))s)"
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo " timeout"
        echo "  ERROR: Backend failed to start"
        kill "$BACKEND_PID" 2>/dev/null || true
        exit 1
    fi
    sleep 1
    echo -n "."
done

# ── Start frontend ──────────────────────────────────────────
if [ "$SKIP_FRONTEND" = false ]; then
    echo "[5/5] Starting frontend on port $FRONTEND_PORT…"
    cd frontend
    NEXT_PUBLIC_API_URL="http://localhost:$BACKEND_PORT" \
    PORT="$FRONTEND_PORT" \
    npm run dev &
    FRONTEND_PID=$!
    cd "$ROOT"
else
    echo "[5/5] Skipping frontend (node not available)"
    FRONTEND_PID=""
fi

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║  Running                                    ║"
echo "║                                             ║"
echo "║  Backend:  http://localhost:$BACKEND_PORT        ║"
echo "║  Health:   http://localhost:$BACKEND_PORT/health ║"
if [ -n "$FRONTEND_PID" ]; then
    echo "║  Frontend: http://localhost:$FRONTEND_PORT        ║"
fi
echo "║                                             ║"
echo "║  Stop:     kill $BACKEND_PID $FRONTEND_PID     ║"
echo "╚══════════════════════════════════════════════╝"

# Trap Ctrl-C to clean up
trap 'echo ""; echo "Shutting down…"; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo "Done."; exit 0' INT TERM

wait
