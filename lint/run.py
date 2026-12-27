#!/usr/bin/env python3
"""Run Verilator using the parameter columns in configurations.csv."""

import csv
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
RTL = ROOT / "rtl"
SCRIPT = ROOT / "script"
LOG_DIR = Path(__file__).resolve().parent / "log"
CSV_FILE = Path(__file__).with_name("configurations.csv")
METADATA = {"name", "kind", "top"}

RTL_FILES = (
    "axicb_mst_if.sv",
    "axicb_slv_if.sv",
    "axicb_slv_ooo.sv",
    "axicb_slv_switch.sv",
    "axicb_slv_switch_rd.sv",
    "axicb_slv_switch_wr.sv",
    "axicb_pipeline.sv",
    "axicb_mst_switch.sv",
    "axicb_mst_switch_rd.sv",
    "axicb_mst_switch_wr.sv",
    "axicb_switch_top.sv",
    "axicb_round_robin.sv",
    "axicb_round_robin_core.sv",
    "axicb_crossbar_lite_top.sv",
)

FLAGS = (
    "--lint-only",
    "+1800-2017ext+sv",
    "-Wall",
    "-Wpedantic",
    "-Wno-VARHIDDEN",
    "-Wno-PINCONNECTEMPTY",
    "-Wno-TIMESCALEMOD",
    f"-I{RTL}",
)
GATED_WARNING = re.compile(r"^%Warning-(?:SELRANGE|WIDTHTRUNC):", re.MULTILINE)


def load_configurations():
    """Load one row per configuration; every non-metadata column is a parameter."""
    with CSV_FILE.open(encoding="utf-8", newline="") as file:
        lines = (line for line in file if line.strip())
        lines = (line for line in lines if not line.lstrip().startswith("#"))
        reader = csv.DictReader(lines, skipinitialspace=True)
        configs = []
        for row in reader:
            row = {
                key.strip(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }
            params = {
                name: value
                for name, value in row.items()
                if name not in METADATA and value
            }
            if row["kind"] not in {"rtl", "generated"}:
                raise ValueError(f"Unknown wrapper kind: {row['kind']}")
            configs.append(
                {
                    "name": row["name"],
                    "kind": row["kind"],
                    "top": row["top"],
                    "parameters": params,
                }
            )
    return configs


def generate_top(config, directory):
    """Render a wrapper whose port lists match MST_NB and SLV_NB."""
    with (RTL / "axicb_crossbar_top.json").open(encoding="utf-8") as file:
        data = json.load(file)

    params = config["parameters"]
    global_config = data["global"]
    for name, value in params.items():
        if name in global_config:
            global_config[name] = value

    masters = int(params.get("MST_NB", global_config["MST_NB"]))
    slaves = int(params.get("SLV_NB", global_config["SLV_NB"]))
    global_config["MST_NB"] = masters
    global_config["SLV_NB"] = slaves
    data["axi_type"] = "axi4"
    data["masters"] = data["masters"][:masters]
    data["slaves"] = data["slaves"][:slaves]

    route_mask = (1 << slaves) - 1
    for master in data["masters"]:
        master["ROUTES"] = f"{slaves}'h{route_mask:x}"

    address_width = int(params.get("AXI_ADDR_W", global_config["AXI_ADDR_W"]))
    address_space = 1 << address_width
    for index, slave in enumerate(data["slaves"]):
        start = index * address_space // slaves
        end = ((index + 1) * address_space // slaves) - 1
        slave["START_ADDR"] = params.get(f"SLV{index}_START_ADDR", start)
        slave["END_ADDR"] = params.get(f"SLV{index}_END_ADDR", end)

    config_path = directory / "config.json"
    with config_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)
        file.write("\n")

    subprocess.run(
        [
            sys.executable,
            str(SCRIPT / "template_top_level.py"),
            "--json",
            str(config_path),
        ],
        cwd=directory,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    return directory / "axicb_crossbar_top.sv"


def lint(config, verilator, temp_dir):
    """Lint one configuration, passing every populated CSV parameter column."""
    params = config["parameters"]
    if config["kind"] == "generated":
        directory = temp_dir / config["name"]
        directory.mkdir()
        full_top = generate_top(config, directory)
    else:
        full_top = RTL / "axicb_crossbar_top.sv"
        if config["top"] == "axicb_crossbar_top":
            masters = int(params.get("MST_NB", "4"))
            slaves = int(params.get("SLV_NB", "4"))
            if masters != 4 or slaves != 4:
                raise ValueError(
                    f"{config['name']}: use kind=generated for non-4x4 topologies"
                )

    sources = [RTL / name for name in RTL_FILES]
    sources.append(full_top)
    command = [
        verilator,
        *FLAGS,
        *(str(path) for path in sources),
        "--top-module",
        config["top"],
        "-Wno-fatal",
        *(f"-G{name}={value}" for name, value in params.items()),
    ]

    report_path = LOG_DIR / f"{config['name']}.log"
    with report_path.open("w", encoding="utf-8") as report:
        version = subprocess.run(
            [verilator, "--version"], check=True, capture_output=True, text=True
        )
        report.write(f"Top-level lint: {config['top']}\n")
        report.write(version.stdout)
        report.write(f"Command: {shlex.join(command)}\n\n")
        result = subprocess.run(
            command, stdout=report, stderr=subprocess.STDOUT, check=False
        )
        report.write(f"\nExit status: {result.returncode}\n")

    text = report_path.read_text(encoding="utf-8")
    findings = re.findall(r"^%Error.*$", text, re.MULTILINE)
    findings.extend(GATED_WARNING.findall(text))
    if result.returncode or findings:
        print(f"ERROR: Lint failed for {config['name']}", file=sys.stderr)
        for finding in findings:
            print(finding, file=sys.stderr)
        return False

    print(f"IP lint report: log/{report_path.name}")
    return True


def main():
    verilator = shutil.which("verilator")
    if not verilator:
        print("ERROR: Verilator is required for RTL lint", file=sys.stderr)
        return 127

    configs = load_configurations()
    LOG_DIR.mkdir(exist_ok=True)

    status = 0
    with tempfile.TemporaryDirectory(
        prefix=".topology-lint.", dir=Path(__file__).resolve().parent
    ) as directory:
        temp_dir = Path(directory)
        for config in configs:
            if not lint(config, verilator, temp_dir):
                status = 1

    print("Lint executed")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
