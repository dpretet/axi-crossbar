# Cocotb Verification Environment (Issue #27)

## Status

Working definition. This document captures the agreed scope and agent
direction. The driver and responder APIs and supported AXI subset remain to
be defined. This is not a complete verification plan or protocol specification.

## Motivation

The existing SystemVerilog/SVUT testbench exercises the crossbar with
pseudo-random traffic. The Cocotb environment is intended to complement it with
readable, directed scenarios whose requests, endpoint behavior, and expected
results are controlled by the test.

The environment should also provide a practical way to explore and test future
features, including cyclic dependency avoidance (CDA, issue #17).

## Agreed initial scope

- Use the existing **4×4 AXI4 crossbar wrapper** in
  `test/cocotb/tb_axi4_4x4.sv`.
- Use **Icarus Verilog** for the initial simulator flow.
- Start with a **directed routing scenario**.
- Keep the Cocotb tests complementary to the existing randomized SVUT
  environment; this work does not replace SVUT.

The existing Cocotb files are a starting skeleton, not a completed functional
testbench. In particular, `test_cdas.py` does not yet issue transactions or
exercise CDA.

## Agent architecture direction

- Develop project-owned AXI initiator and target responder agents using
  Cocotb. Do not depend on `cocotbext-axi` or `cocotb-bus`.
- The existing wrapper's initiator-side ports are `slv0` through `slv3`;
  target-side ports are `mst0` through `mst3`.
- Give each target its own memory. Initiators routed to a target share that
  memory; separate targets have separate storage.
- Start with memory-backed responders. Defer synthetic data responses because
  SVUT already exercises that style of randomized traffic.
- Transaction helpers issue operations and return results. Scenarios or
  checkers compare results with expectations.

The existing routing smoke test used `cocotbext-axi`; its passing run is
historical integration evidence, not the selected architecture. The agent
requirements and library review are in
[`doc/simulation/driver_responder_agents.md`](../simulation/driver_responder_agents.md).
The current smoke test and requirements still use that dependency. Replacing
them is part of implementing the new agents.

## Running the tests

`./flow.sh sim` runs the existing SVUT suites followed by the Cocotb suite.
`./flow.sh sim cocotb` runs only Cocotb, while `./flow.sh sim axi4` and
`./flow.sh sim axi4lite` retain their existing SVUT-only selection.

The host must provide Python 3.13.x as `python3.13` and Icarus Verilog. These
are system prerequisites; the test script does not install them. On macOS with
Homebrew, Python can be installed with `brew install python@3.13`.

The Cocotb script creates and uses the dedicated `test/cocotb/venv`, and
installs the pinned dependencies from `test/cocotb/requirements.txt` inside
that environment. Run the script or flow command instead of invoking Cocotb
tools from a system Python environment.

## Goals to refine

The testbench should make it straightforward to:

- Express directed traffic and expected outcomes in Python.
- Control target-side behavior, including response timing and backpressure.
- Observe handshakes and transactions at the crossbar interfaces.
- Check request routing, completion routing, and transaction contents.
- Run scenarios reproducibly and report failures with enough context to debug.
- Add randomized traffic later where it complements directed tests.

The planned environment has one reusable initiator per `slv*` port and one
memory-backed responder per `mst*` port. Passive monitors and scoreboards
remain separate from active responder behavior.

## Candidate scenario progression

1. **Existing smoke test:** a single read from `slv0` to `0x1040`, mapped to
   `mst1`, using initiator ID `0x10`. The target data is unique at that address.
2. **First agent scenario:** for each initiator in turn, write data and read it
   back from the target selected by the address map.
3. **Basic behavior:** add unmapped and route-restricted (`DECERR`) cases,
   response routing, and controlled backpressure.
4. **Concurrency:** add multiple outstanding requests, arbitration, and
   same-ID ordering.
5. **CDA:** define deterministic stimulus and success criteria for issue #17.
6. **Performance:** define latency or bandwidth measurements separately.

This progression is a proposal for discussion, not a commitment that every
scenario is in the first implementation.

## Initial limitations

- The initial target is one existing 4×4 AXI4 wrapper and Icarus; this does not
  establish support for AXI4-Lite, every generated topology, or every
  parameter combination.
- A Cocotb testbench is not, by itself, a complete AXI protocol-compliance
  suite or a formal proof of correctness.
- Progress and deadlock checks depend on the modeled endpoints eventually
  accepting requests and returning responses. Tests must make those
  assumptions explicit.
- Latency and bandwidth results describe the simulated configuration and
  endpoint models; they are not hardware performance guarantees.
- CDC coverage and simulator portability beyond Icarus are not part of the
  agreed initial baseline.

## Open decisions

- Define the driver and responder APIs and the initial AXI feature subset.
- Define outstanding-request limits, ID allocation, burst support, and
  sideband checks.
- Define how Python reads the selected configuration and sets up each target's
  memory, clocks, delays, and backpressure.
- Define the responsibilities of agents, passive monitors, checkers, and
  scoreboards.
- Decide when to add AXI4-Lite, CDC, other generated topologies, and
  performance measurements.
- Specify the CDA traffic pattern and pass/fail criteria before testing issue
  #17.

## Repository references

- Existing Cocotb wrapper: `test/cocotb/tb_axi4_4x4.sv`
- Existing Cocotb setup and test: `test/cocotb/tb_axi4_4x4.py`,
  `test/cocotb/test_cdas.py`
- Existing Cocotb build and run scripts: `test/cocotb/makefile`,
  `test/cocotb/sim.sh`
- Existing randomized testbench: `test/svut/README.md`
- Cocotb agent design: `doc/simulation/driver_responder_agents.md`
- Crossbar architecture: `doc/arch/architecture.md`
- CDA background: `doc/arch/issue17_cyclic_dependency_avoidance.md`
