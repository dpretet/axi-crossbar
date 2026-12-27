# Cocotb AXI Driver and Responder Agents

## Purpose

This note guides development of project-owned Cocotb agents for the 4×4 AXI4
crossbar. It is a design guide, not a finalized API or protocol specification.
The agents should complement SVUT with readable, controllable scenarios.

## Agreed direction

- Use Cocotb primitives; do not depend on `cocotbext-axi` or `cocotb-bus`.
  The `cocotb-bus` maintainers have ended active maintenance
  ([issue #117](https://github.com/cocotb/cocotb-bus/issues/117)).
- In this wrapper, initiators connect to `slv0`–`slv3`; target responders
  connect to `mst0`–`mst3`.
- Give each target its own memory. Initiators routed to that target share it;
  the same address on another target is separate storage.
- Start with memory-backed responders: writes persist and reads return stored
  data. Defer the SVUT synthetic-data mode.
- Transaction helpers issue operations and return results. Scenarios or
  checkers compare results with expectations.
- Use the same selected configuration for SV and Cocotb. Drive clocks from
  its settings and release reset synchronously in each clock domain.
- The first scenario is sequential: each initiator writes, reads back, then
  hands off to the next.

## What to learn from SVUT

`test/svut/src/mst_driver.sv` and `slv_monitor.sv` provide four initiators and
four active responders. The `slv_monitor` is also a checker, not a passive-only
monitor.

The SV driver uses fixed-seed LFSRs for repeatable traffic. It varies addresses,
IDs, bursts, valid timing, and response readiness. It tracks outstanding
requests and checks IDs, data, responses, sidebands, burst completion, and
timeouts.

The responder varies request readiness and response timing. It checks write
data and sidebands, and generates read data and responses from the address.
Each target responds in FIFO order; different targets can respond at different
rates. SVUT already covers this synthetic-data stress, so Cocotb need not copy
it just for parity.

## Useful ideas from `cocotbext-axi`

The reviewed version was 0.1.28. Useful ideas include:

- Separate logic for AW, W, B, AR, and R handshakes.
- Transaction-level reads and writes with IDs and sidebands.
- Burst handling, byte strobes, and per-ID response tracking.
- Per-target sparse memory and controllable channel pauses.
- Separate read and write workers.

Keep both transaction-level helpers and access to channel activity. The helpers
make scenarios simple; channel visibility helps debug routing and ordering.

## Design cautions

`cocotbext-axi` builds its channel buses on `cocotb-bus`; replacing only its
signal-name binder would not remove that dependency. The old `Bus` assumes
flattened, name-based signals, does not describe port roles or clock timing,
and is tightly coupled to private handle attributes.

Also avoid copying these patterns:

- Hidden worker tasks started by constructors or reset callbacks; use clear
  task ownership and lifecycle.
- Reset handling that only watches edges; reset may already be active at
  startup ([issue #116](https://github.com/alexforencich/cocotbext-axi/issues/116)).
- Deprecated Cocotb APIs observed in the local run: `setimmediatevalue`,
  `Edge`, and `Event.data`.
- A target model with only FIFO responses and fixed `OKAY`/`SLVERR` behavior.
  Keep richer errors and ordering as explicit future features.

The reviewed master also has a reported ID-range boundary issue and a WRAP
burst 4 KiB splitting issue. Details are in
[`cocotb-testbench.md`](../engineering-notes/cocotb-testbench.md). These are
cautions, not a claim that every part of the library is incorrect.

## Capabilities to develop

### Initiator driver

- One reusable agent per `slv*` interface.
- Read and write operations that return response, ID, and read data.
- Correct valid/ready behavior, with independent AW and W handshakes.
- The agreed AXI4 subset: bursts, IDs, strobes, and configured sidebands.
- Multiple outstanding requests with responses matched to their IDs.
- Bounded waits, useful failure context, and optional seeded timing gaps.

### Target responder

- One responder and one independent memory per `mst*` interface.
- Apply `WSTRB` on writes; return stored bytes on reads.
- Preserve IDs and return correct response and `RLAST` information.
- Allow controlled response delays and backpressure.
- Leave advanced error responses and out-of-order behavior for a later decision.

### Testbench environment

- Build four initiators and four responders from the shared configuration.
- Own clocks and resets centrally; release each reset on its associated clock.
- Keep passive monitors and scoreboards separate from active responders.
- Support coordinated driver tasks later; the first scenario stays sequential.
- Keep seeds and configuration visible so failures can be reproduced.

## Open API decisions

- Transaction method arguments and result structure.
- Initial burst and sideband support.
- Outstanding limits and automatic versus caller-provided IDs.
- How Python receives the selected configuration and sets up per-target memory.
- Which delay, backpressure, and error controls tests can select.
- Which checks belong in agents, monitors, scoreboards, and scenarios.

## References

- SVUT driver and responder: `test/svut/src/mst_driver.sv`,
  `test/svut/src/slv_monitor.sv`
- SVUT topology and scenarios:
  `test/svut/src/axicb_crossbar_top_testbench.sv`
- Cocotb wrapper/setup: `test/cocotb/tb_axi4_4x4.sv`,
  `test/cocotb/tb_axi4_4x4.py`
- Cocotb scope: `doc/arch/issue27_cocotb.md`
- Cocotb library review: `doc/engineering-notes/cocotb-testbench.md`
