#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
[ -f .env ] || cp .env.example .env
docker compose up -d --build
printf '%s\n' 'Aplicația este disponibilă la http://localhost:3022'
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open http://localhost:3022 >/dev/null 2>&1 || true
fi
