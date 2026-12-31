#!/bin/bash
# Quick check of a running backend. For another address:
#   BACKEND_URL=https://my-backend.example.com ./test-backend.sh

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
BACKEND_URL="${BACKEND_URL%/}"
failed=0

for path in /health /api/v1/status /api/v1/documents; do
    if body=$(curl -fsS --max-time 10 "$BACKEND_URL$path"); then
        echo "✅ $path"
        echo "   $body"
    else
        echo "❌ $path"
        failed=1
    fi
done

if [ "$failed" -ne 0 ]; then
    echo
    echo "Is the backend running at $BACKEND_URL?"
    echo "Start it from backend/ with: uvicorn app.main:app --reload"
fi
exit "$failed"
