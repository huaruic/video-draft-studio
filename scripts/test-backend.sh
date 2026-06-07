#!/usr/bin/env bash
set -euo pipefail

if [[ -x ".venv/bin/python" ]]; then
  .venv/bin/python -m pytest backend/tests
else
  python -m pytest backend/tests
fi
