# Cocotb testbench scope

## Accepted

- **Context:** Initial definition of the Cocotb verification environment for
  issue #27.
- **Decision:** Start with the existing 4×4 AXI4 wrapper and Icarus Verilog;
  use directed routing as the first scenario. The Cocotb environment
  complements, rather than replaces, the randomized SVUT testbench.
- **Rationale:** Establish a small, understandable scenario-based test flow
  before expanding the bench to more complex behaviors such as CDA.
- **Evidence:** User-aligned scope in `doc/arch/issue27_cocotb.md`; current
  wrapper in `test/cocotb/tb_axi4.sv`; existing SVUT scope in
  `test/svut/README.md`.
- **Next step:** Refine component architecture, first transaction details,
  broader feature support, and flow/CI integration before implementation.

- **Decision:** Use `cocotbext-axi` as a source of standard AXI bus/channel
  components and transaction-level drivers/responders. Do not develop a
  general-purpose AXI BFM from scratch. Add project-specific setup, checking,
  and custom responders only where scenarios require them.
- **Rationale:** The library provides reusable AXI plumbing, while the
  crossbar's directed scenarios and CDA-specific endpoint behavior need
  project-owned orchestration and checks.
- **Evidence:** User-aligned choice; upstream
  [`AxiMaster`](https://github.com/alexforencich/cocotbext-axi/blob/264319c17f0869e4d0efb15ad0e6d74e3bef453c/cocotbext/axi/axi_master.py),
  [`AxiSlave`](https://github.com/alexforencich/cocotbext-axi/blob/264319c17f0869e4d0efb15ad0e6d74e3bef453c/cocotbext/axi/axi_slave.py),
  [channel abstractions](https://github.com/alexforencich/cocotbext-axi/blob/264319c17f0869e4d0efb15ad0e6d74e3bef453c/cocotbext/axi/axi_channels.py),
  and [AXI regression tests](https://github.com/alexforencich/cocotbext-axi/blob/264319c17f0869e4d0efb15ad0e6d74e3bef453c/tests/axi/test_axi.py).

## Verified by source review and local integration

Review performed 2026-12-04 against upstream commit
`264319c17f0869e4d0efb15ad0e6d74e3bef453c` (source version 0.1.29). The latest
PyPI release observed was 0.1.28, so the exact dependency version for this
repository was pinned to 0.1.28 for the initial integration.

On 2026-12-04, `./flow.sh sim cocotb` passed the directed routing test using the
test-local venv with Python 3.13, Cocotb 2.0.1, cocotb-bus 0.3.0,
cocotbext-axi 0.1.28, and Icarus Verilog 13.0. The test issued an AXI read
through `slv0` with ID `0x10` to address `0x1040`, observed the data unique to
target `mst1`, and received an `OKAY` response. This confirms the tested
`AxiBus.from_prefix()` bindings, basic transaction flow, and chosen dependency
combination for the current 4×4 wrapper.

- The host's default `python3` was 3.15. Attempting to use it failed during
  dependency installation because Cocotb 2.0.1 explicitly rejects Python
  versions newer than 3.13. The Cocotb runner therefore defaults to the
  explicitly supported `python3.13`; this is a constraint of the pinned
  Cocotb release, not a requirement imposed by cocotbext-axi's PyPI metadata.
- `AxiBus.from_prefix()` provides bus binding for prefixed signal names, and
  the library has separate channel sources, sinks, and monitors. The binding
  works with the crossbar's flattened ports in the directed routing test.
- `AxiMaster` supports transaction-level read/write calls, explicit IDs and
  sidebands, and multiple in-flight operations. Its transaction API generates
  and may split bursts; use lower-level channel components when a scenario
  needs exact beat/channel control.
- The built-in `AxiSlave` processes read and write traffic sequentially and
  normally returns `OKAY`. It is suitable for simple target models, but does
  not directly provide arbitrary concurrent, out-of-order target behavior for
  CDA. Its channel components or a scenario-specific responder may be needed.
- The channel source/sink abstractions support pause generators for controlled
  backpressure. The package does not provide a complete crossbar scoreboard
  or a single full-interface AXI monitor; project-specific checking remains
  necessary.
- The passing Cocotb 2.0.1 run emits deprecation warnings from the library for
  `setimmediatevalue`, `Edge`, and `Event.data`. They are not test failures, but
  should be revisited before a Cocotb release removes those APIs.
- In the reviewed `AxiMaster` source, explicit read/write ID validation uses
  `id > 2**id_width`, which does not reject the first out-of-range value
  `2**id_width`. Avoid invalid-ID tests through that API unless this is fixed
  or independently guarded.
- The reset helper watches reset edges. Upstream
  [issue #116](https://github.com/alexforencich/cocotbext-axi/issues/116)
  reports that a reset already active at simulation start can be missed.
  Exercise reset startup in our integration.
- Upstream
  [issue #133](https://github.com/alexforencich/cocotbext-axi/issues/133)
  reports incorrect splitting of WRAP bursts at 4-KB boundaries by the
  high-level master. This is outside the initial routing scenario, but avoid
  relying on that case without a focused check.

## Open validation

- Keep dependency versions pinned and run the Cocotb test in CI.
- The smoke test uses a post-reset BFM startup and a valid ID. Test initially
  asserted reset handling and invalid-ID checking separately if those become
  required behavior.
- Before CDA testing, define whether the built-in target model is sufficient;
  otherwise implement a small project-specific responder using the library's
  channel primitives.
