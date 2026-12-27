---
name: Scripting
description: Write and maintain simple, readable repository scripts.
---

# Scripting

Use this skill when creating or changing shell or Python scripts in this
repository.

## Language and style

- Use Bash by default for flow and command orchestration.
- If Python 3 would make a script substantially clearer, explain why and ask
  before switching unless the user requested Python.
- Keep scripts short and straightforward. Avoid unnecessary abstractions and
  duplicate logic.
- Comment scripts by default. Explain the script's purpose, major sections, and
  non-obvious decisions; do not narrate obvious syntax.
- Keep comments accurate as behavior changes.

## Environment and dependencies

- Use the shared environment through `script/venv.sh` when script dependencies
  are needed.
- Do not create a separate environment for each script or install packages
  globally.
- Respect a subsystem's explicitly designated environment when repository
  guidance requires one.
- Check that required tools are available. Do not install system tools
  automatically.
- Run ShellCheck on Bash scripts. If ShellCheck is missing, ask the user about
  installing it before continuing with that check.
- Run Ruff on Python scripts. If Ruff is missing, ask the user before installing
  it; use the repository-designated environment.
- Use the repository's pinned dependency files; do not upgrade dependencies
  opportunistically.

## Robustness

- Resolve paths from the script location, not the caller's current directory.
- Quote shell expansions and use `set -euo pipefail` for executable Bash
  scripts unless there is a specific reason not to.
- Keep scripts safe to rerun. Write generated logs to the documented log
  directory and isolate temporary files in a temporary directory with cleanup.
- For data-driven scripts, iterate configuration fields generically when
  extensibility is required; avoid parameter allowlists that must be edited for
  each new configuration field.
- Report missing tools, malformed input, and failed commands clearly, and
  propagate a non-zero status.

## Validation

- Run ShellCheck and `bash -n` for changed Bash scripts.
- Run `ruff check` and `python3 -m py_compile` for changed Python scripts.
- Run the narrowest relevant flow or smoke test and report its exact result.
- Do not claim a check passed unless it was run successfully.
