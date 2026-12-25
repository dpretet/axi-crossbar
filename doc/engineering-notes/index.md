# Engineering Notes

This index points to concise, repository-owned memory about durable decisions,
implementation constraints, non-obvious behavior, and reproducible findings.
It is not a task log or a substitute for the specifications.

Current RTL, tests, architecture documentation, and normative protocol
specifications remain authoritative. Check note evidence against those sources
before relying on a note. See the
[engineering-notes skill](../../.opencode/skills/engineering-notes/SKILL.md)
for how to consult, write, and update notes.

## Topic notes

- [Cocotb testbench scope](cocotb-testbench.md) — issue #27 scope, the decision
  to build project-owned AXI agents with configuration-driven wrapper clocks,
  historical library review, and open validation needs.
