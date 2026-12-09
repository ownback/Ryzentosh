#!/bin/sh
# Control-plane CI checks (run by .github/workflows/ci.yml when executable). Stdlib-only tests; no network, no ESP.
set -eu
cd "$(dirname "$0")/.."
PY=/usr/bin/python3; [ -x "$PY" ] || PY=python3
"$PY" -m unittest discover -s tests -t tests -p 'test_*.py' -v
