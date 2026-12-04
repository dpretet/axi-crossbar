# Cocotb Verification Environment (Issue #27)

## Status

Working definition. This document captures the agreed starting scope and the
questions to settle before implementing the testbench. It is not a complete
verification plan or an AXI protocol specification.

## Motivation

The existing SystemVerilog/SVUT testbench exercises the crossbar with
pseudo-random traffic. The Cocotb environment is intended to complement it with
readable, directed scenarios whose requests, endpoint behavior, and expected
results are controlled by the test.

The environment should also provide a practical way to explore and test future
features, including cyclic dependency avoidance (CDA, issue #17).

## Agreed initial scope

- Use the existing **4×4 AXI4 crossbar wrapper** in
  `test/cocotb/tb_axi4.sv`.
- Use **Icarus Verilog** for the initial simulator flow.
- Start with a **directed routing scenario**.
- Keep the Cocotb tests complementary to the existing randomized SVUT
  environment; this work does not replace SVUT.

The existing Cocotb files are a starting skeleton, not a completed functional
testbench. In particular, `test_cdas.py` does not yet issue transactions or
exercise CDA.

## AXI library choice

Use `cocotbext-axi` for standard AXI bus/channel components and
transaction-level drivers and responders. Do not develop a general-purpose AXI
BFM from scratch. The project still owns its test orchestration, scoreboards,
and any scenario-specific responders the library does not provide.

The first directed routing smoke test now binds the library to this wrapper.
Its known limitations and remaining validation are tracked in
[`doc/engineering-notes/cocotb-testbench.md`](../engineering-notes/cocotb-testbench.md).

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

Candidate project-level components are request **drivers**, target
**responders**, passive **monitors**, and shared checkers or scoreboards. Their
APIs and division of responsibilities are not yet decided.

## Candidate scenario progression

1. **Routing:** the first test issues a single-beat read from `slv0` to
   `0x1040`, which is mapped to `mst1` in the default configuration. Each
   target has distinct data at that address; the test uses initiator ID `0x10`
   and checks the returned data and response.
2. **Basic behavior:** consider unmapped-address and route-restriction
   (`DECERR`) cases, ID-based completion routing, and controlled backpressure.
3. **Concurrency:** consider arbitration, multiple outstanding requests, and
   same-ID ordering.
4. **CDA:** develop a deterministic scenario based on the agreed behavior for
   issue #17, once its stimulus and success criteria are specified.
5. **Performance:** consider latency or bandwidth measurements separately,
   with explicit measurement definitions and configuration.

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

- Define where `cocotbext-axi` components are sufficient and where
  project-specific monitors, checkers, or responders are needed, particularly
  for CDA.
- Define additional routing cases, including write routing and which sideband
  fields should be checked.
- Define how the testbench represents endpoint configuration, address maps,
  IDs, delays, and backpressure.
- Decide which reusable checkers and scoreboards are needed for the initial
  scenarios.
- Decide how test selection, simulator configuration, and Cocotb execution
  should integrate with the repository's existing flows and CI.
- Decide when to add AXI4-Lite, CDC, other generated topologies, and
  performance measurements.
- Specify the exact CDA traffic pattern and pass/fail criteria before using the
  testbench to validate issue #17.

## Repository references

- Existing Cocotb wrapper: `test/cocotb/tb_axi4.sv`
- Existing Cocotb setup and test: `test/cocotb/tb.py`,
  `test/cocotb/test_cdas.py`
- Existing Cocotb build and run scripts: `test/cocotb/makefile`,
  `test/cocotb/sim.sh`
- Existing randomized testbench: `test/svut/README.md`
- Crossbar architecture: `doc/arch/architecture.md`
- CDA background: `doc/arch/issue17_cyclic_dependency_avoidance.md`
