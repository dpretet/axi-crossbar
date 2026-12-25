#!/usr/bin/env bash

# -e: exit if one command fails
# -u: treat unset variable as an error
# -f: disable filename expansion upon seeing *, ?, ...
# -o pipefail: causes a pipeline to fail if any command fails
# set -e -o pipefail

source ./src/functions.sh

RED='\033[0;31m'
BLUE='\033[0;34m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Defines passed to the simulation. Read from read_config() config files
DEFINES=""
MAX_TRAFFIC=5000
TIMEOUT=700000
TC="../tb_config/*.cfg"
NOWAVE=0
NODEBUG=0

test_ret=0
ret=0
fails="Fails: "

#------------------------------------------------------------------------------
# Main
#------------------------------------------------------------------------------

main() {

    echo "INFO: Start AXI-Crossbar Random Testsuite"

    PID=$$
    echo "PID: $PID"

    rm -fr simulation.log
    rm -fr wave
    rm -fr ./*.fst
    rm -fr ./*.txt
    mkdir wave

    # Get configuration from command line
    get_args "$@"

    # Check round-robin priority-level widths once before the configurations
    ROUND_ROBIN_REPORT="axicb_round_robin_testbench.log"
    svutRun -t ./src/axicb_round_robin_testbench.sv \
            -f ./src/round_robin_files.f \
            -fst \
            > "$ROUND_ROBIN_REPORT" 2>&1
    ret=$?
    if grep -q "ERROR:" "$ROUND_ROBIN_REPORT"; then
        ret=1
    fi
    if [[ $ret != 0 ]]; then
        fails="$fails axicb_round_robin"
    fi
    test_ret=$((test_ret+$ret))

    # Run all configurations one by one
    for config in $TC; do
        runner $config
    done

    # Check if errors occured and exit
    check_status
}

main "$@"
