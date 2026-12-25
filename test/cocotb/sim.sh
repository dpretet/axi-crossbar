#!/usr/bin/env bash
# distributed under the mit license
# https://opensource.org/licenses/mit-license.php

set -euo pipefail

DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV="$DIR/venv"
PYTHON="${PYTHON:-python3.13}"

if [[ ${1:-} == clean ]]; then
    rm -rf cocotb_build
    rm -f *.xml
    rm -f *.log
    exit 0
fi

if [[ ! -f "$VENV/bin/activate" ]]; then
    "$PYTHON" -m venv "$VENV"
fi

source "$VENV/bin/activate"
python -m pip install -q -r "$DIR/requirements.txt"

make WAVES=1
