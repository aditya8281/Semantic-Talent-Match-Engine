#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "╔══════════════════════════════════════════════╗"
echo "║  Semantic Talent Match Engine — Docker Start ║"
echo "╚══════════════════════════════════════════════╝"

# ── Utilities ─────────────────────────────────────────────
source scripts/find_port.sh

# ── Check deps ──────────────────────────────────────────────
echo "[1/5] Checking dependencies…"

if ! command -v docker &>/dev/null; then
    echo "  ERROR: docker not found. Install Docker first."
    exit 1
fi

if ! docker compose version &>/dev/null 2>&1; then
    echo "  ERROR: docker compose plugin not found."
    exit 1
fi

# ── Environment ──────────────────────────────────────────────
echo "[2/5] Loading configuration…"

if [ -f .env ]; then
    echo "  Using .env file"
    export $(grep -v '^\s*#' .env | xargs)
else
    echo "  No .env — using defaults"
fi

# Find free host ports (overrides any .env values)
BACKEND_HOST_PORT=$(find_free_port "${BACKEND_HOST_PORT:-8000}")
FRONTEND_HOST_PORT=$(find_free_port "${FRONTEND_HOST_PORT:-3000}")
export BACKEND_HOST_PORT FRONTEND_HOST_PORT

# CORS: lock to the dynamically assigned frontend origin
export CORS_ORIGINS="http://localhost:$FRONTEND_HOST_PORT"

echo "  Backend host port: $BACKEND_HOST_PORT → container 8000"
echo "  Frontend host port: $FRONTEND_HOST_PORT → container 3000"

# ── Build ────────────────────────────────────────────────────
echo "[3/5] Building images…"

docker compose build
echo "  Build complete."

# ── Start ───────────────────────────────────────────────────
echo "[4/5] Starting services…"

docker compose up -d

# ── Wait for readiness ──────────────────────────────────────
echo -n "  Waiting for backend…"
for i in $(seq 1 60); do
    if curl -s "http://localhost:$BACKEND_HOST_PORT/health" >/dev/null 2>&1; then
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

# ── Done ────────────────────────────────────────────────────
echo ""
echo "[5/5] All services running."
echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║  Running                                    ║"
echo "║                                             ║"
echo "║  Backend:  http://localhost:$BACKEND_HOST_PORT        ║"
echo "║  Health:   http://localhost:$BACKEND_HOST_PORT/health ║"
echo "║  Frontend: http://localhost:$FRONTEND_HOST_PORT        ║"
echo "║                                             ║"
echo "║  Logs:     docker compose logs -f           ║"
echo "║  Stop:     docker compose down              ║"
echo "╚══════════════════════════════════════════════╝"
