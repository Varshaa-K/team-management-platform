#!/usr/bin/env bash
set -e
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

stop_pid() {
  local pid_file="$1"
  [ -f "$pid_file" ] || return 0
  local pid
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    if command -v taskkill.exe >/dev/null 2>&1; then
      taskkill.exe //PID "$pid" //T //F >/dev/null 2>&1 || true
    elif command -v taskkill >/dev/null 2>&1; then
      taskkill //PID "$pid" //T //F >/dev/null 2>&1 || true
    else
      kill "$pid" 2>/dev/null || true
      for _ in 1 2 3 4 5; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
      done
    fi
  fi
  rm -f "$pid_file"
}

stop_pid ".run/frontend.pid"
stop_pid ".run/backend.pid"
rm -rf .run

# Bounded Windows fallback: stop only processes that own the application's ports.
if command -v powershell.exe >/dev/null 2>&1; then
  powershell.exe -NoProfile -Command 'foreach($port in 3000,8000){Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue}}' >/dev/null 2>&1 || true
fi
echo "TeamFlow services stopped."
