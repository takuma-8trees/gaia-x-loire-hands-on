#!/bin/sh
set -eu
cd "$(dirname "$0")"
command -v git >/dev/null
command -v docker >/dev/null
docker compose version >/dev/null
python3 -m venv --system-site-packages .venv
if ! .venv/bin/python -c 'import cryptography' 2>/dev/null; then
  .venv/bin/python -m pip install cryptography==41.0.7
fi
.venv/bin/python setup.py
docker compose -f compose.json config --quiet
printf '\nReady: docker compose -f compose.json up -d\n'
