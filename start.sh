#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
export PATH="/c/Program Files/nodejs:$PATH"

if [ -x ".venv/Scripts/python.exe" ]; then
  PYTHON_LAUNCHER=".venv/Scripts/python.exe"
elif command -v py >/dev/null 2>&1 && py -3.12 --version >/dev/null 2>&1; then
  PYTHON_LAUNCHER="py -3.12"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_LAUNCHER="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_LAUNCHER="python"
else
  echo "Error: Python 3.12 is required."
  exit 1
fi
if [ -x "/mnt/c/Program Files/nodejs/node.exe" ]; then
  NODE="/mnt/c/Program Files/nodejs/node.exe"
  run_npm() { cmd.exe /c npm "$@"; }
elif command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
  NODE="$(command -v node)"
  run_npm() { npm "$@"; }
else
  echo "Error: Node.js is required."
  exit 1
fi

if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
export PATH="/c/Program Files/nodejs:$PATH"
: "${JWT_SECRET:=change-this-secret-in-production}"
export JWT_SECRET
if [ -z "${DATABASE_URL:-}" ]; then
  echo "Error: DATABASE_URL is required. Copy .env.example to .env and configure PostgreSQL."
  exit 1
fi
case "$DATABASE_URL" in
  postgresql://*|postgresql+psycopg2://*) ;;
  *)
    echo "Error: This application requires PostgreSQL. Set DATABASE_URL in .env."
    exit 1
    ;;
esac
export DATABASE_URL
export FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"
export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:8000}"

echo "Checking backend..."
if [ ! -d ".venv" ]; then
  $PYTHON_LAUNCHER -m venv .venv
fi
if [ -f ".venv/Scripts/python.exe" ]; then
  PYTHON=".venv/Scripts/python.exe"
else
  PYTHON=".venv/bin/python"
fi
if ! "$PYTHON" -c "import fastapi, uvicorn, sqlalchemy" >/dev/null 2>&1; then
  "$PYTHON" -m pip install -q --disable-pip-version-check -r backend/requirements.txt
fi

cd frontend
if [ ! -d "node_modules" ]; then
  run_npm install
fi
cd "$ROOT_DIR"

mkdir -p .run logs
if command -v powershell.exe >/dev/null 2>&1; then
  ROOT_WIN="C:/$(printf '%s' "${ROOT_DIR#/mnt/c/}")"
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "./launch.ps1" -Root "$ROOT_WIN"
else
  "$PYTHON" -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 > logs/backend.log 2>&1 &
  BACKEND_PID=$!
  echo "$BACKEND_PID" > .run/backend.pid
  cd frontend
  npm run dev -- --hostname 0.0.0.0 --port 3000 > ../logs/frontend.log 2>&1 &
  FRONTEND_PID=$!
  echo "$FRONTEND_PID" > ../.run/frontend.pid
  cd "$ROOT_DIR"
fi

echo "TeamFlow is starting"
echo "Frontend: http://localhost:3000"
echo "Backend/API docs: http://localhost:8000/docs"
echo "Services remain running in the background. Use ./stop.sh to stop them."
