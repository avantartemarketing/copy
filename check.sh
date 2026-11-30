#!/usr/bin/env bash
# The one check, run before anything is pushed: every Python test (V1's golden copy among them) and,
# once V2 has a front end, the end-to-end run through a release. Exits non-zero on any failure.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi
fi
export PYTHONDONTWRITEBYTECODE=1
"$PY" -m pytest -q -p no:cacheprovider
if [ -f tests/e2e/v2.cjs ]; then
  node tests/e2e/v2.cjs
fi
echo "check: ok"
