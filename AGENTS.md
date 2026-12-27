# AXI Crossbar project guidance

`README.md` is an overview, not a complete specification: confirm behavior in the
RTL, tests, and documentation in `doc/`.

## Documentation lookup

- Use `doc/arch/` for axi-crossbar-specific architecture, interfaces, and
  implementation behavior, including `architecture.md`, `io_parameter.md`, and
  `id.md`. Verify behavior against the RTL and tests as well.
- For AMBA AXI/ACE protocol requirements, start at
  `doc/amba-axi4/amba_axi_protocol_spec.md` and read the relevant Part file
  (`part-a.md` through `part-g.md`) and chapter/section. Cite the Part and
  chapter/section when the conclusion depends on the protocol. This is Arm
  IHI 0022H.c; distinguish its normative requirements from the behavior this
  IP actually supports, which must be checked in the architecture documentation,
  RTL, and tests.

## Engineering memory

- Use `doc/engineering-notes/index.md` as the entry point to concise,
  repository-owned engineering memory. These notes supplement, but never
  override, specifications, current RTL, tests, or architecture documentation.
- Load the `engineering-notes` skill for the detailed procedure when consulting
  or updating notes.
- For substantive RTL changes, debugging, or root-cause investigations, the
  task preparer reads the index and only relevant topic notes. Its handoff
  records applicable notes with status and evidence, or says that none apply.
- Only focused engineering-memory updates are pre-authorized; this does not
  authorize unrelated documentation changes. The main agent records
  user-aligned decisions, the builder records confirmed implementation findings,
  and the verifier supplies evidence but does not edit notes.

Before changing RTL, read the relevant module and architecture notes; preserve
existing interfaces, parameter behavior, reset behavior, and bus/protocol
handshakes unless the task explicitly changes them.

## Working in this repository

- **Environment boundary:** Do not install or upgrade system tools, language
  runtimes, or global Python packages. It is allowed to create or repair a
  repository-local virtual environment and install that environment's pinned
  dependencies. If a system dependency or compatible interpreter is missing,
  stop and ask the user rather than invoking a package manager. When running
  Cocotb, use only `test/cocotb/venv` for Python dependencies and tools.
- **Authorization gate:** Treat a checklist of remaining work, a feature
  description, or a design discussion as a request to understand, analyze, or
  plan—not as authorization to write code or edit files. Write or modify code
  only when the user explicitly asks for code or implementation. Modify RTL,
  tests, documentation, or configuration only when the user explicitly asks for
  those changes, except for the focused engineering-memory updates above.
  Answers that clarify behavior or approve a design choice do not by themselves
  authorize implementation. If intent is unclear, ask before editing.
- Make the smallest change that satisfies the request. Avoid unrelated edits and
  refactors. Do not remove existing code to fix a feature or defect unless
  removal is necessary and you explain why it is the right solution.
- Apply this rule to scripts and source files: change only what is required for
  the requested behavior. Do not make opportunistic or adjacent changes; ask
  before expanding scope.
- Follow the style of neighboring SystemVerilog and testbench code. Keep code
  lines at 100 characters or fewer.
- For Bash or Python script changes, load the `scripting` skill and follow its
  language, shared-environment, commenting, and linting guidance.
- Work through decisions with the user incrementally. Keep explanations concise,
  address one question at a time, and avoid large unsolicited code or explanation
  dumps.
- Write in concise, simple, easy-to-understand language. Use the language
  appropriate to the user, and explain technical terms when needed.
- Keep lines in repository documentation at 100 characters or fewer; wrap
  prose instead of writing long lines.
- For RTL changes, identify the affected core/platform configuration and add or
  update a relevant test when practical.
- Do not overwrite unrelated user changes or generated outputs. Some flow
  commands update logs and build artifacts; inspect the working tree before and
  after running them.

## Verification

Use the narrowest relevant checks, based on the change and the CI definitions in
`.github/workflows/ci.yaml`:

- RTL lint: `./flow.sh lint` (requires Verilator; writes reports under `lint/`).
- Simulations: `./flow.sh sim axi4` or `./flow.sh sim axi4lite` (requires
  Icarus Verilog and SVUT; updates simulation outputs).
- Cocotb simulation: `./flow.sh sim cocotb` for Cocotb only, or `./flow.sh sim`
  for the full suite. Cocotb tests must always use the local
  `test/cocotb/venv`; use `test/cocotb/sim.sh` or the flow command rather than
  host `python`, `pip`, `cocotb-config`, or a bare `make`. The supported
  environment is Python 3.13 with the versions pinned in
  `test/cocotb/requirements.txt`.
- Synthesis: `./flow.sh syn axi4` or `./flow.sh syn axi4lite` (requires Yosys
  and updates synthesis outputs); use when the change affects synthesis or
  when explicitly requested.

Do not claim a check passed unless it was run successfully. If a dependency is
missing or a flow cannot run, report that and the exact command attempted.
When running Cocotb manually, invoke Python tools through
`test/cocotb/venv/bin/`; never install Cocotb dependencies into the system
Python environment.

## Agent workflow

- Keep routing proportional to the task:
  - Handle explanations, exploration, review-only, documentation-only, and
    script-only work directly unless the user requests delegation.
  - For debugging or root-cause investigations, use `task-preparer` to gather
    relevant engineering memory. Do not start implementation without explicit
    authorization.
  - For explicitly authorized RTL implementation, use
    `task-preparer` → `builder` → `verifier` in sequence by default. The
    post-implementation verifier is part of the default route.
- Pass the original request and a concise, structured handoff between stages;
  do not forward full conversation transcripts or repeat unrelated evidence.
  The handoff should identify scope, constraints, relevant files and evidence,
  acceptance criteria, validation commands, and unresolved decisions.
- Use the verifier's pre-implementation plan-review mode only when scope or
  assumptions warrant it. Provide the original request and task-preparer
  handoff; this review neither implements nor validates code. Resolve material
  ambiguity with the user before building.
- The main agent coordinates stages and remains responsible for final
  integration. Do not run implementation and independent verification
  concurrently.
- Follow an explicit user request to use or skip a stage. Do not ask for
  redundant approval when a clear implementation task is already authorized.
- Before preparing a commit, load the `commit-message` skill for repository
  message guidance. This does not authorize committing; the user must request
  the commit explicitly.
