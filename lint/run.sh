#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
RTL_DIR="$ROOT_DIR/rtl"

if ! command -v verilator >/dev/null 2>&1; then
    printf 'ERROR: Verilator is required for RTL lint\n' >&2
    exit 127
fi

VERILATOR="$(command -v verilator)"

RTL_FILES=(
    "$RTL_DIR/axicb_mst_if.sv"
    "$RTL_DIR/axicb_slv_if.sv"
    "$RTL_DIR/axicb_slv_ooo.sv"
    "$RTL_DIR/axicb_slv_switch.sv"
    "$RTL_DIR/axicb_slv_switch_rd.sv"
    "$RTL_DIR/axicb_slv_switch_wr.sv"
    "$RTL_DIR/axicb_pipeline.sv"
    "$RTL_DIR/axicb_mst_switch.sv"
    "$RTL_DIR/axicb_mst_switch_rd.sv"
    "$RTL_DIR/axicb_mst_switch_wr.sv"
    "$RTL_DIR/axicb_switch_top.sv"
    "$RTL_DIR/axicb_round_robin.sv"
    "$RTL_DIR/axicb_round_robin_core.sv"
    "$RTL_DIR/axicb_crossbar_top.sv"
    "$RTL_DIR/axicb_crossbar_lite_top.sv"
)

COMMON_FLAGS=(
    --lint-only
    +1800-2017ext+sv
    -Wall
    -Wpedantic
    -Wno-VARHIDDEN
    -Wno-PINCONNECTEMPTY
    -Wno-TIMESCALEMOD
    "-I$RTL_DIR"
)

contains_lint_error() {
    local report="$1"

    grep -q '^%Error' "$report" ||
        grep -Eq '^%Warning-(SELRANGE|WIDTHTRUNC):' "$report"
}

run_ip_lint() {
    local name="$1"
    local top="$2"
    shift 2
    local report="${name}.log"
    local -a config=("$@")
    local -a command=(
        "$VERILATOR"
        "${COMMON_FLAGS[@]}"
        "${RTL_FILES[@]}"
        --top-module "$top"
        -Wno-fatal
        "${config[@]}"
    )

    {
        printf 'Top-level lint: %s\n' "$top"
        "$VERILATOR" --version
        printf 'Command:'
        printf ' %q' "${command[@]}"
        printf '\n\n'
    } > "$report"

    if "${command[@]}" >> "$report" 2>&1; then
        if contains_lint_error "$report"; then
            printf 'Exit status: 1 (lint error found in report)\n' >> "$report"
            printf 'ERROR: Verilator report for %s contains a lint error\n' \
                "$name" >&2
            return 1
        fi
        printf 'Exit status: 0 (warnings, if any, are recorded above)\n' >> "$report"
        printf 'IP lint report: %s\n' "$report"
    else
        local status=$?
        printf 'Exit status: %s\n' "$status" >> "$report"
        printf 'ERROR: Verilator failed for %s; see %s\n' "$top" "$report" >&2
        return "$status"
    fi
}

run_ip_lint axicb_crossbar_lite_top axicb_crossbar_lite_top
run_ip_lint axicb_crossbar_top axicb_crossbar_top
run_ip_lint axicb_switch_top_mst2_slv2_lvl4 axicb_switch_top \
    -GMST_NB=2 \
    -GSLV_NB=2 \
    -GNUM_PRIORITY_LVL=4 \
    -GPRIORITY_W=2 \
    "-GMST_ROUTES=4'hf" \
    "-GMST_ID_MASK=16'h2010" \
    "-GMST_OSTDREQ_NUM=16'h0404" \
    -GAWCH_W=45 \
    -GWCH_W=9 \
    -GBCH_W=10 \
    -GARCH_W=45 \
    -GRCH_W=18

printf 'Lint executed'
exit 0
