#!/bin/sh
set -eu
cd "$(dirname "$0")"
command -v git >/dev/null
command -v docker >/dev/null
docker compose version >/dev/null
if python3 -c 'import cryptography' 2>/dev/null; then
  python3 -m venv --system-site-packages --without-pip .venv
else
  python3 -m venv .venv
  .venv/bin/python -m pip install cryptography==41.0.7
fi
.venv/bin/python src/setup.py
docker compose -f run/compose.json config --quiet
printf '\nReady: docker compose -f run/compose.json up -d\n'
