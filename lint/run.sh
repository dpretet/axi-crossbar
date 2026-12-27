#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"

# Generate and lint configurations using the shared script environment.
source "$ROOT_DIR/script/venv.sh"
venv
exec "$VENV_PYTHON" "$SCRIPT_DIR/run.py"
