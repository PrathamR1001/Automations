#!/usr/bin/env bash
# Serves this folder locally so fetch() calls to the n8n webhooks behave
# exactly like they would on a real hosted site (not file:// quirks).
# Stays local-only: no tunnel, no public domain.
set -euo pipefail
cd "$(dirname "$0")"
PORT="${1:-8080}"
echo "StackRev demo site: http://localhost:$PORT/index.html"
echo "Dashboard:           http://localhost:$PORT/dashboard.html"
echo "(n8n must already be running: ../start-demo.sh)"
python serve.py "$PORT"
