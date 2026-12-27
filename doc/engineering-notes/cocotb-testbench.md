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
  wrapper in `test/cocotb/tb_axi4_4x4.sv`; existing SVUT scope in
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
- **Implementation:** `AxiResponder` owns a sparse byte-addressed `AxiMemory`
  by default. It applies valid WSTRB lanes, returns stored read data, and
  preserves transaction IDs with in-order responses. `configure_responses()`
  selects fixed 2-bit `BRESP` and `RRESP` values; both default to `OKAY`, and
  response overrides do not suppress memory accesses.
- **Evidence:** `test/cocotb/axi_agents/cocotbext/axi_agents/responder.py`,
  `memory.py`, and `burst.py`.
- **Verification:** All tests in `test/cocotb/test_dummy.py` pass via
  `./flow.sh sim cocotb` (5/5 at 2088 ns). They cover an expected read timeout;
  narrow and aligned transfers; strobes; FIXED and WRAP bursts; response IDs
  and non-OKAY codes; seeded backpressure; two initiators writing to shared
  target memory concurrently; traffic to distinct target memories; and
  same-master read/write overlap without asserting ordering; and VALID/payload
  stability under READY stalls.
- **Next step:** Add 4KB-boundary and response-policy tests.
- **Decision:** Transaction helpers issue operations and return results;
  scenarios or checkers own expected-value assertions.
- **Evidence:** User-aligned decisions recorded in
  `doc/simulation/driver_responder_agents.md`; SVUT reference agents in
  `test/svut/src/mst_driver.sv` and `test/svut/src/slv_monitor.sv`.

- **Decision:** The low-level transaction API should expose AXI transaction
  fields directly, including IDs, `AxLEN`, `AxSIZE`, burst attributes,
  sidebands, and per-beat write data and strobes. The agent handles handshakes
  and channel sequencing rather than silently translating a byte-length API.
- **Decision:** Transaction methods use concise names such as `addr`, `len`,
  `size`, `burst`, and `id`; values retain their raw AXI field meanings.
  `read()` returns all R-channel fields for every beat, and `write()` returns
  the B-channel response fields.
- **Decision:** Require `addr`, `len`, `size`, `burst`, and `id`. Default
  `lock`, `cache`, `prot`, `qos`, `region`, and omitted user sidebands to zero.
- **Decision:** The low-level `write()` helper derives `WLAST` from `len`;
  callers provide the beat payloads, and the final beat is marked internally.
  Write data, strobes, and optional per-beat user values use parallel sequences
  with `len + 1` entries. An empty strobe sequence means all valid byte lanes
  for each beat are enabled; explicit strobes outside the lanes allowed by
  address, size, and burst are rejected.
- **Decision:** Initially allow one active read and one active write per
  initiator concurrently; serialize additional operations of the same type.
- **Implementation:** `AxiMaster.read()` and `AxiMaster.write()` compose the
  channel sources and sinks; result records are in `transactions.py`.
- **Evidence:** User decision on 2026-12-26.
- **Next step:** Add multiple-outstanding coverage; retain direct channel access
  for deliberately malformed traffic.

- **Decision:** Reusable channel source/sink blocks must support controllable
  pacing and backpressure; continuous, always-ready traffic must not be the only
  available behavior.
- **Decision:** Configure maximum source-side valid gaps and sink-side ready
  stalls per channel. Draw each delay uniformly from zero through its maximum;
  zero disables that delay. Scenarios opt in by setting nonzero limits.
- **Decision:** Use one seed per agent and derive independent, repeatable
  random streams for its channels.
- **Implementation:** `AxiTiming(seed, valid_gap_max, ready_stall_max)` carries
  these settings. `AxiSource.send()` and `AxiSink.receive()` provide the generic
  single-transfer source and sink behavior.
- **Rationale:** Scenarios should be able to exercise realistic, non-continuous
  valid/ready traffic and crossbar buffering while keeping runs reproducible.
- **Evidence:** User decision on 2026-12-26; design guide capabilities in
  `doc/simulation/driver_responder_agents.md`; current building blocks in
  `test/cocotb/axi_agents/cocotbext/axi_agents/timing.py`, `source.py`, and
  `sink.py`.
- **Next step:** Add coverage for concurrent agents and per-channel pacing
  variation.

- **Decision:** Generate Cocotb wrapper clocks in SystemVerilog from the
  selected shared configuration. Cocotb waits on those clocks instead of
  generating them in Python.
- **Rationale:** SVUT already uses the configuration's clock values. Generating
  clocks in the wrapper avoids parsing the same settings again in Python.
  Config values are full periods in ns; SV toggles clocks after half-period
  delays using real division so odd periods are preserved.
- **Evidence:** The selected config in `test/tb_config/` is passed as Icarus
  defines by `test/cocotb/makefile`. Both
  `test/cocotb/tb_axi4_4x4.sv` and
  `test/svut/src/axicb_crossbar_top_testbench.sv` generate clocks from those
  defines. `test/cocotb/tb_axi4_4x4.py` waits on clock edges and releases each
  reset on its associated clock.
- **Next step:** Verify configured periods and per-domain reset release across
  additional supported configurations.

- **Decision:** Name the current topology-specific wrapper and reset helper
  `tb_axi4_4x4.sv` and `tb_axi4_4x4.py`, distinguishing them from a future
  reusable testbench environment.
- **Evidence:** User decision on 2026-12-27; Cocotb flow selects
  `tb_axi4_4x4` in `test/cocotb/makefile`.
- **Next step:** Design the reusable environment around explicit initiator and
  target port maps; topology-specific HDL wrappers remain separate.

## Historical library review and integration

The initial routing smoke test used `cocotbext-axi` 0.1.28 with Cocotb 2.0.1
and `cocotb-bus` 0.3.0. On 2026-12-04,
`./flow.sh sim cocotb` passed for a single read through `slv0` to `mst1`.
This is historical integration evidence; these libraries are not the chosen
foundation for the project-owned agents.

`test/cocotb/test_routing.py` remains as a historical test using
`cocotbext-axi`; the default Cocotb flow now uses the project-owned smoke test.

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

- Verify configured periods and per-domain reset release across configurations.
- Add coverage for 4KB boundaries and other burst edge cases. The timeout check
  currently uses an outer `with_timeout`; transaction methods do not yet bound
  their own waits.
- Response codes are fixed per responder for now; per-address or per-beat
  response policies remain open.
