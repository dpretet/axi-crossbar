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

    grep -q '^%Error' "$report" || grep -Eq '^%Warning-(SELRANGE|WIDTHTRUNC):' "$report"
}

print_lint_findings() {
    local report="$1"

    grep -E '^%Error|^%Warning-(SELRANGE|WIDTHTRUNC):' "$report" >&2 || true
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
            print_lint_findings "$report"
            return 1
        fi
        printf 'Exit status: 0 (warnings, if any, are recorded above)\n' >> "$report"
        printf 'IP lint report: %s\n' "$report"
    else
        local status=$?
        printf 'Exit status: %s\n' "$status" >> "$report"
        printf 'ERROR: Verilator failed for %s; see %s\n' "$top" "$report" >&2
        print_lint_findings "$report"
        return "$status"
    fi
}

run_crossbar_config() {
    local priority_levels="$1"
    local mst_pipeline="${2:-0}"
    local slv_pipeline="${3:-0}"
    local user_support="${4:-0}"
    local effective_levels="$priority_levels"
    local name="axicb_crossbar_top_m4_s4_p${priority_levels}"

    if ((priority_levels <= 1)); then
        effective_levels=1
    fi

    name+="_mp${mst_pipeline}_sp${slv_pipeline}_u${user_support}"

    run_ip_lint "$name" \
        axicb_crossbar_top \
        -GAXI_ADDR_W=16 \
        -GAXI_ID_W=8 \
        -GAXI_DATA_W=8 \
        -GAXI_SIGNALING=1 \
        -GMST_NB=4 \
        -GSLV_NB=4 \
        "-GMST_PIPELINE=$mst_pipeline" \
        "-GSLV_PIPELINE=$slv_pipeline" \
        "-GUSER_SUPPORT=$user_support" \
        -GAXI_AUSER_W=2 \
        -GAXI_WUSER_W=2 \
        -GAXI_BUSER_W=2 \
        -GAXI_RUSER_W=2 \
        "-GNUM_PRIORITY_LVL=$effective_levels" \
        "-GMST0_ROUTES=4'hf" \
        "-GMST1_ROUTES=4'hf" \
        "-GMST2_ROUTES=4'hf" \
        "-GMST3_ROUTES=4'hf"
}

# Default 4x4 AXI4-lite crossbar
run_ip_lint axicb_crossbar_lite_top axicb_crossbar_lite_top
# Default 4x4 AXI4 crossbar
run_ip_lint axicb_crossbar_top axicb_crossbar_top

config_lint_status=0
# NUM_PRIORITY_LVL=0/1 disables priority; 2 through 4 enable priority levels.
run_crossbar_config 0 || config_lint_status=1
run_crossbar_config 1 || config_lint_status=1
run_crossbar_config 2 || config_lint_status=1
run_crossbar_config 3 || config_lint_status=1
run_crossbar_config 4 || config_lint_status=1
# The global wrapper instantiates all four master and slave interfaces.
run_crossbar_config 4 1 0 0 || config_lint_status=1
run_crossbar_config 4 0 1 0 || config_lint_status=1
run_crossbar_config 4 0 0 1 || config_lint_status=1

printf 'Lint executed'
exit "$config_lint_status"
