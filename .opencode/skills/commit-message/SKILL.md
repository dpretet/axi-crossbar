---
name: Commit Message
description: Prepare and review commit messages for the repository.
---

# Commit Messages

Use this skill when the user asks to prepare or review a Git commit in this
repository. Loading this skill does not authorize creating a commit.

## Message guidance

Always use this exact two-part format:

```text
<New|Change|Fix|Doc>: <concise imperative title>

<descriptive body explaining the purpose and substance of the change>
```

The title must begin with exactly one of `New:`, `Change:`, `Fix:`, or `Doc:`.
Choose the prefix that best describes the main purpose:

- `New:` introduces a capability, test, or tool.
- `Change:` changes or refactors existing behavior without primarily fixing a
  defect.
- `Fix:` corrects a defect.
- `Doc:` changes documentation only.

Always include a useful body, even for a small commit. Describe why the change
was needed and what it changes; include important behavior or compatibility
notes when relevant. Mention validation only when it was actually performed.
Do not add a generic validation footer, invent test results, use an unprefixed
title, or return commentary outside the commit message unless requested.

Keep every commit-message line at 100 characters or fewer. This follows the
repository-wide rule: wrap lines in any repository document at 100 characters
or fewer.

## Before committing

1. Confirm the user authorized the commit.
2. Inspect `git status --short` and review the staged diff. Stage only the
   intended files, except when the user explicitly asks to commit all changes;
   in that case, inspect and include the complete worktree deliberately.
3. Ensure relevant validation has passed; do not claim tests that were not run.
4. Commit with the prepared message, then verify the resulting commit
   and worktree status.

Do not amend, squash, or rewrite an existing commit unless the user explicitly
asks for it.

## Examples

```text
New: Add directed Cocotb routing test

Exercise address decoding through the 4×4 AXI4 wrapper with distinct target
responses, using the Cocotb AXI drivers and responders.
```

```text
Change: Use the local Cocotb virtual environment

Run Cocotb tools from the test-local environment so dependency versions remain
isolated from the system Python installation.
```

```text
Fix: Support xRESP on iCache

The core didn't support at all BRESP or RRESP on response channels. Now the
attribute is transported across the core.
```

```text
Doc: Clarify Cocotb setup requirements

Document the supported Python and package versions, explain how the local
virtual environment is used, and describe the Cocotb commands in the flow.
```
