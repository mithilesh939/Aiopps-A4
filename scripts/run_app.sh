#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
exec .venv/bin/python -m streamlit run app/main.py \
  --server.address 127.0.0.1 \
  --server.port 8502 \
  --server.maxUploadSize 50 \
  --browser.gatherUsageStats false
