# Working style

## Approvals
- The user runs releases: commits and pushes to `main` only when they ask in the current message.
- A feature's spec and a bug's explanation are approved before code.

## Tests
- Test policy: normal. New tests are allowed when useful; never one written only to diagnose.
  The repo's suite is `python scripts/validate.py`; hooks are verified by smoke runs and skills by
  real sessions.

## Commits
- Short, direct messages that describe the shipped outcome (AGENTS.md). Releases read
  `Release x.y.z: <outcome>`.
- Never add the agent's name as co-author (user's global rules).

## Shell and style
- The user runs PowerShell only: every command handed over uses PowerShell syntax.
- Never the em dash, in code, docs or replies.
- Keep the screen quiet: report outcomes, not noise.
