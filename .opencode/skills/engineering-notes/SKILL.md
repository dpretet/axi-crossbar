---
name: Engineering Notes
description: Consult or maintain durable, evidence-backed engineering memory for this RTL IP repository
---

# Engineering Notes

Use this skill when preparing a substantive RTL change or debugging
investigation, or when recording a confirmed reusable design or implementation
finding. The repository-owned notes live in `doc/engineering-notes/`; start at
its `index.md`.

## Authority and scope

- Specifications, current architecture documentation, RTL, and tests remain
  authoritative. Notes preserve context and rationale; they do not define
  protocol requirements or override current evidence.
- Record durable decisions, constraints, non-obvious gotchas, and reproducible
  diagnoses. Do not create a note for every task or store transcripts, raw logs,
  secrets, or copied normative specification text.
- Engineering-memory updates are pre-authorized by the repository guidance.
  This does not authorize unrelated documentation or implementation changes.

## Consult notes

1. Read `doc/engineering-notes/index.md`.
2. Read only topic notes relevant to the task.
3. Check each note's status and evidence against current RTL, tests,
   documentation, and specifications before relying on it.
4. In a task-preparer handoff, include applicable note paths, statuses, evidence,
   and relevance. If none apply, say so.

## Record or update a note

Capture a finding incrementally once it is durable enough to be useful. The main
agent records user-aligned design decisions; the builder records confirmed,
non-obvious implementation findings. Do not turn an assumption into a fact.

Use one of these statuses:

- `accepted`: a user-aligned design or repository policy decision.
- `verified`: a finding confirmed by current code, a relevant test, or a
  reproducible investigation.
- `provisional`: plausible but not yet fully confirmed.
- `open`: unresolved, with a specific question or next step.

Create a focused topic file under `doc/engineering-notes/` and add a link to the
index in the same change. Include the status, date/context, concise decision or
finding, rationale or impact, and links to evidence such as RTL paths, document
sections, test names, or exact reproduction commands. For `provisional` and
`open` notes, make the uncertainty and next step explicit. Keep the note short
and scoped; update the authoritative specification or architecture document if
the requirement itself changes rather than duplicating it in memory.

At task completion, report the note updated or state that no durable knowledge
needed recording. The verifier does not edit notes; it passes verified
evidence to the main agent.
