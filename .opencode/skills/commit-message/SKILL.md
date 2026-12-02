---
name: Commit Message
description: Prepare and review commit messages for the repository.
---

# Commit Messages

Use this skill when the user asks to prepare or review a Git commit in this
repository. Loading this skill does not authorize creating a commit.

## Message guidance

Keep the subject concise, imperative, and specific. Existing history uses both
plain subjects (`Update README`) and capitalized category prefixes such as
`New:`, `Fix:` and `Change:`. Follow the user's requested format or the convention of
nearby commits; do not require a fixed prefix.

Add a body when it helps explain why the change was needed, its scope or
compatibility impact, or relevant validation. Do not invent test results or add
a generic validation footer.

```text
<concise imperative summary>

<why the change is needed and what it changes>
<important behavior, scope, or compatibility notes>
<validation performed, when useful>
```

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
Change: Document the architecture under doc/arch

Move architecture documents into their own directory and update references to
match.
```

```text
Update README

Clarify the supported AXI configurations and link to the architecture chapter.
```

```text
Fix: Support xRESP on iCache

The core didn't support at all BRESP or RRESP on response channels. Now the
attribute is transported across the core.
```
