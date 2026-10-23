#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [ "$#" -eq 0 ]; then
  set -- up -d
fi
exec docker compose -p da3408-a4-mithilesh \
  -f compose.yaml -f compose.alerting.yaml "$@"
