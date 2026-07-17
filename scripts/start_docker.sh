#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "╔══════════════════════════════════════════════╗"
echo "║  Semantic Talent Match Engine — Docker Start ║"
echo "╚══════════════════════════════════════════════╝"

# ── Check deps ──────────────────────────────────────────────
echo "[1/4] Checking dependencies…"

if ! command -v docker &>/dev/null; then
    echo "  ERROR: docker not found. Install Docker first."
    exit 1
fi

if ! docker compose version &>/dev/null 2>&1; then
    echo "  ERROR: docker compose plugin not found."
    exit 1
fi

# ── Environment ──────────────────────────────────────────────
echo "[2/4] Loading configuration…"

if [ -f .env ]; then
    echo "  Using .env file"
else
    echo "  No .env — using defaults (port 8000)"
fi

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
FRONTEND_API_URL="${FRONTEND_API_URL:-http://localhost:$BACKEND_PORT}"

echo "  Backend:  port $BACKEND_PORT"
echo "  Frontend: port $FRONTEND_PORT → API $FRONTEND_API_URL"

# ── Build & start ───────────────────────────────────────────
echo "[3/4] Building images (first time)…"

export BACKEND_PORT FRONTEND_PORT FRONTEND_API_URL
docker compose build
echo "  Build complete."

echo "[4/4] Starting services…"

docker compose up -d

# ── Wait for readiness ──────────────────────────────────────
echo -n "  Waiting for backend…"
for i in $(seq 1 60); do
    if curl -s "http://localhost:$BACKEND_PORT/health" >/dev/null 2>&1; then
        echo " ready ($((i))s)"
        break
    fi
    if [ "$i" -eq 60 ]; then
        echo " timeout"
        echo "  ERROR: Backend didn't become healthy within 60s"
        echo "  Check logs: docker compose logs backend"
        exit 1
    fi
    sleep 1
    echo -n "."
done

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║  Running                                    ║"
echo "║                                             ║"
echo "║  Backend:  http://localhost:$BACKEND_PORT        ║"
echo "║  Health:   http://localhost:$BACKEND_PORT/health ║"
echo "║  Frontend: http://localhost:$FRONTEND_PORT        ║"
echo "║                                             ║"
echo "║  Logs:     docker compose logs -f           ║"
echo "║  Stop:     docker compose down              ║"
echo "╚══════════════════════════════════════════════╝"
