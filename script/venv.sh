#!/usr/bin/env bash

# Resolve the shared script environment from this file, regardless of caller cwd.
VENV_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$VENV_SCRIPT_DIR/venv"
VENV_PYTHON=""

venv() {
    if [[ ! -d "$VENV_DIR" ]]; then
        if ! command -v python3 >/dev/null 2>&1; then
            printf 'ERROR: Python 3 is required to create %s\n' "$VENV_DIR" >&2
            return 1
        fi
        printf 'Creating virtual environment: %s\n' "$VENV_DIR"
        python3 -m venv "$VENV_DIR"
    fi

    local candidate
    for candidate in "$VENV_DIR"/bin/python "$VENV_DIR"/bin/python3 \
        "$VENV_DIR"/bin/python3.*; do
        if [[ -x "$candidate" ]]; then
            VENV_PYTHON="$candidate"
            break
        fi
    done
    if [[ -z "$VENV_PYTHON" || ! -f "$VENV_DIR/bin/activate" ]]; then
        printf 'ERROR: Invalid virtual environment: %s\n' "$VENV_DIR" >&2
        return 1
    fi

    # The activation script is created with the venv and cannot be resolved statically.
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    printf 'Activated virtual environment: %s\n' "$VENV_DIR"

    if ! "$VENV_PYTHON" -m pip install -r "$VENV_SCRIPT_DIR/requirements.txt" \
        >/dev/null 2>&1; then
        printf 'ERROR: Failed to install pinned script requirements\n' >&2
        return 1
    fi
}
