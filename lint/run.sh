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

run_switch_config() {
    local masters="$1"
    local slaves="$2"
    local priority_levels="$3"
    local effective_levels="$priority_levels"
    local priority_width=2
    local route_width=$((masters * slaves))
    local route_mask=$(((1 << route_width) - 1))
    local id_width=$((8 * masters))
    local ostdreq_value=0
    local index
    local routes_config
    local id_mask_config
    local ostdreq_config

    if ((priority_levels <= 1)); then
        effective_levels=1
        priority_width=1
    elif ((priority_levels == 2)); then
        priority_width=1
    fi

    for ((index = 0; index < masters; index++)); do
        ostdreq_value=$(((ostdreq_value << 8) | 4))
    done

    printf -v routes_config "%d'h%x" "$route_width" "$route_mask"
    printf -v id_mask_config "%d'h0" "$id_width"
    printf -v ostdreq_config "%d'h%x" "$id_width" "$ostdreq_value"

    run_ip_lint "axicb_switch_top_m${masters}_s${slaves}_p${priority_levels}" \
        axicb_switch_top \
        -GAXI_ADDR_W=8 \
        -GAXI_ID_W=8 \
        -GAXI_DATA_W=8 \
        -GAXI_SIGNALING=1 \
        "-GMST_NB=$masters" \
        "-GSLV_NB=$slaves" \
        "-GNUM_PRIORITY_LVL=$effective_levels" \
        "-GPRIORITY_W=$priority_width" \
        -GMST_PRIORITY=0 \
        "-GMST_ROUTES=$routes_config" \
        "-GMST_ID_MASK=$id_mask_config" \
        "-GMST_OSTDREQ_NUM=$ostdreq_config" \
        -GAWCH_W=45 \
        -GWCH_W=9 \
        -GBCH_W=10 \
        -GARCH_W=45 \
        -GRCH_W=18
}

# Default 4x4 AXI4-lite crossbar
run_ip_lint axicb_crossbar_lite_top axicb_crossbar_lite_top
# Default 4x4 AXI4 crossbar
run_ip_lint axicb_crossbar_top axicb_crossbar_top

switch_lint_status=0
# NUM_PRIORITY_LVL=0/1 disables priority; 2 through 4 enable priority levels.
run_switch_config 2 2 0 || switch_lint_status=1
run_switch_config 2 2 1 || switch_lint_status=1
run_switch_config 2 2 2 || switch_lint_status=1
run_switch_config 2 2 3 || switch_lint_status=1
run_switch_config 2 2 4 || switch_lint_status=1
# Cover the documented 2..4 master/slave configurations at four priority levels.
run_switch_config 2 3 4 || switch_lint_status=1
run_switch_config 2 4 4 || switch_lint_status=1
run_switch_config 3 2 4 || switch_lint_status=1
run_switch_config 3 3 4 || switch_lint_status=1
run_switch_config 3 4 4 || switch_lint_status=1
run_switch_config 4 1 4 || switch_lint_status=1
run_switch_config 4 2 4 || switch_lint_status=1
run_switch_config 4 3 4 || switch_lint_status=1
run_switch_config 4 4 4 || switch_lint_status=1

printf 'Lint executed'
exit "$switch_lint_status"
