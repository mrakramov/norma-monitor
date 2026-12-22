#!/bin/sh
# Background loop: collect new documents, then let Claude draft summaries.
# Interval in seconds (default 30 minutes).
INTERVAL="${WORKER_INTERVAL:-1800}"
while true; do
  python -m app.cli collect lex || true
  python -m app.cli collect regulation || true
  python -m app.cli process --limit 20 || true
  sleep "$INTERVAL"
done
