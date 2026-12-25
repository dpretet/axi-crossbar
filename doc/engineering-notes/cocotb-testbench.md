# Cocotb testbench scope

## Accepted

- **Context:** Issue #27; agent direction clarified on 2026-12-24 after review
  of `cocotb-bus` issue #117 and `cocotbext-axi` 0.1.28.
- **Decision:** Start with the existing 4×4 AXI4 wrapper and Icarus Verilog;
  use directed routing as the first scenario. The Cocotb environment
  complements, rather than replaces, the randomized SVUT testbench.
- **Rationale:** Establish a small, understandable scenario-based test flow
  before expanding the bench to more complex behaviors such as CDA.
- **Evidence:** User-aligned scope in `doc/arch/issue27_cocotb.md`; current
  wrapper in `test/cocotb/tb_axi4.sv`; existing SVUT scope in
  `test/svut/README.md`.

- **Decision:** Develop project-owned AXI initiator and target responder agents
  on Cocotb primitives. Do not depend on `cocotbext-axi` or `cocotb-bus`.
- **Rationale:** `cocotbext-axi` depends on `cocotb-bus`, whose maintainers
  ended active maintenance and announced plans to archive it. Own agents let
  the project limit behavior to its needs and reduce dependency risk.
- **Decision:** Give each target its own memory, shared by every initiator
  routed to that target. Start with memory-backed reads and writes; defer
  synthetic address-derived responses.
- **Rationale:** This supports write/read and shared-target scenarios. SVUT
  already provides repeatable synthetic random stress, so Cocotb need not
  duplicate that behavior.
- **Decision:** Transaction helpers issue operations and return results;
  scenarios or checkers own expected-value assertions.
- **Evidence:** User-aligned decisions recorded in
  `doc/simulation/driver_responder_agents.md`; SVUT reference agents in
  `test/svut/src/mst_driver.sv` and `test/svut/src/slv_monitor.sv`.

- **Decision:** Generate Cocotb wrapper clocks in SystemVerilog from the
  selected shared configuration. Cocotb waits on those clocks instead of
  generating them in Python.
- **Rationale:** SVUT already uses the configuration's clock values. Generating
  clocks in the wrapper avoids parsing the same settings again in Python.
  Config values are full periods in ns; SV toggles clocks after half-period
  delays using real division so odd periods are preserved.
- **Evidence:** The selected config in `test/tb_config/` is passed as Icarus
  defines by `test/cocotb/makefile`. Both
  `test/cocotb/tb_axi4.sv` and `test/svut/src/axicb_crossbar_top_testbench.sv`
  generate clocks from those defines. `test/cocotb/tb.py` waits on clock edges
  and releases each reset on its associated clock.
- **Next step:** Verify configured periods and per-domain reset release across
  additional supported configurations.

## Historical library review and integration

The initial routing smoke test used `cocotbext-axi` 0.1.28 with Cocotb 2.0.1
and `cocotb-bus` 0.3.0. On 2026-12-04,
`./flow.sh sim cocotb` passed for a single read through `slv0` to `mst1`.
This is historical integration evidence; these libraries are not the chosen
foundation for the project-owned agents.

The current smoke test and requirements still use these packages. Removing
them is part of replacing that test with the project-owned agents.

- `cocotbext-axi` separates AXI channels, supports byte transactions, IDs,
  bursts, sparse memory, and channel pauses. These are useful design references.
- `cocotbext-axi` builds channel buses on `cocotb-bus`; replacing only its
  name-based signal binder would not remove the dependency. The old Bus model
  assumes flattened signal names and does not describe roles or clock timing.
- The reviewed target responds in FIFO order and normally returns `OKAY`;
  failures produce `SLVERR`. The high-level APIs also hide some channel detail.
- The local run emitted deprecation warnings for `setimmediatevalue`, `Edge`,
  and `Event.data`. The review also found ID-range and WRAP-burst issues.
  Details and source references are in
  `doc/simulation/driver_responder_agents.md`.
- The `cocotb-bus` maintainers' maintenance notice is
  [issue #117](https://github.com/cocotb/cocotb-bus/issues/117).

## Open validation

- Define the supported AXI subset, API, and outstanding-request limits before
  implementing agents.
- Verify configured periods and per-domain reset release across configurations.
- Add focused tests for memory writes/readback, ID response routing, burst
  handling, backpressure, and timeout reporting as those features are built.
