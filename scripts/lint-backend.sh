#!/usr/bin/env bash
set -euo pipefail

if [[ -x ".venv/bin/ruff" ]]; then
  .venv/bin/ruff check backend
else
  python -m ruff check backend
fi
