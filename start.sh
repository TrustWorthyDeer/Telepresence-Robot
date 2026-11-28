#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

export TELEPRESENCE_TLS_CERT="$HOME/telepresence.pem"
export TELEPRESENCE_TLS_KEY="$HOME/telepresence-key.pem"

for certificate in "$TELEPRESENCE_TLS_CERT" "$TELEPRESENCE_TLS_KEY"; do
  if [[ ! -f "$certificate" ]]; then
    printf 'TLS file not found: %s\n' "$certificate" >&2
    exit 1
  fi
done

if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
  PYTHON="$SCRIPT_DIR/.venv/bin/python"
else
  PYTHON="${PYTHON:-python3}"
fi

printf 'Starting telepresence robot. Press Ctrl+C to stop cleanly.\n'
exec "$PYTHON" app.py
