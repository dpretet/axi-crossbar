#!/usr/bin/env bash

# distributed under the mit license
# https://opensource.org/licenses/mit-license.php

# -e: exit if one command fails
# -u: treat unset variable as an error
# -f: disable filename expansion upon seeing *, ?, ...
# -o pipefail: causes a pipeline to fail if any command fails
set -euo pipefail

# Get current script path (applicable even if is a symlink)
SOURCE="${BASH_SOURCE[0]}"
while [ -h "$SOURCE" ]; do
  DIR="$( cd -P "$( dirname "$SOURCE" )" >/dev/null 2>&1 && pwd )"
  SOURCE="$(readlink "$SOURCE")"
  [[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
DIR="$( cd -P "$( dirname "$SOURCE" )" >/dev/null 2>&1 && pwd )"

# Python virtual environment directory
VENV_DIR="$DIR/venv"
VENV_PYTHON="$VENV_DIR/bin/python"
PYTHON="${PYTHON:-python3.13}"

venv() {
    if ! command -v "$PYTHON" >/dev/null 2>&1; then
        echo "ERROR: Python interpreter '$PYTHON' is not available"
        echo "Python 3.13 is required for the pinned Cocotb test environment."
        exit 1
    fi

    local expected_version actual_version
    expected_version="$("$PYTHON" -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')"
    actual_version=""
    if [ -x "$VENV_PYTHON" ]; then
        actual_version="$("$VENV_PYTHON" -c 'import sys; print(".".join(map(str, sys.version_info[:2])))' 2>/dev/null || true)"
    fi

    # Recreate an absent, broken, or differently-versioned environment.
    if [ "$actual_version" != "$expected_version" ]; then
        echo "🐍 Creating Python $expected_version virtual environment in $VENV_DIR..."
        "$PYTHON" -m venv --clear "$VENV_DIR"
    fi

    # Install Python dependencies
    if [ -f "$DIR/requirements.txt" ]; then
        echo "📦 Installing Python dependencies..."
        "$VENV_PYTHON" -m pip install --disable-pip-version-check -r "$DIR/requirements.txt"
    fi

    "$VENV_PYTHON" -c 'import cocotb, cocotbext.axi; print(f"Using cocotb {cocotb.__version__}, cocotbext-axi {cocotbext.axi.__version__}")'
}

help() {
    echo "CocoTB Help"
    exit 0;
}

run() {

    echo "INFO: Start CocoTB Testbench"
    venv
    cd "$DIR"
    PATH="$VENV_DIR/bin:$PATH" make \
        PYTHON="$VENV_PYTHON" \
        PYTHON_BIN="$VENV_PYTHON" \
        SIM_BUILD=sim_build/cocotb \
        COCOTB_RESULTS_FILE=sim_build/cocotb/results.xml \
        WAVES=0
}

main() {

    # Print help
    if [[ ${1:-} == "-h" || ${1:-} == "help" ]]; then
        help
        exit 0
    fi

    run
}

main "$@"
