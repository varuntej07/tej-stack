---
paths:
  - "plugins/*/scripts/**"
  - "plugins/*/hooks/**"
  - "plugins/tej-stack/bin/**"
---
# Resilience profiles

Every network call, process spawn or model call belongs to one profile. Real behavior per
subsystem is in each `.context/1-docs/ARCH-*.md` section 4.

## FastFail

Hooks run inside a user's session: a person waits on every one.
Paths: `plugins/*/scripts/**`, `plugins/*/hooks/**`, `plugins/tej-stack/bin/check-update.sh`.

1. **Zero retries.** No retry loop or backoff inside a hook.
2. **Explicit deadline under the hook timeout** (speed-dial: 1.5 s fetch inside a 3 s hook,
   `plugins/speed-dial/scripts/speed-dial.mjs:24-26`; orient must finish well inside 10 s,
   `plugins/tej-core/scripts/orient.sh:6-10`).
3. **Fail open.** A hook's own failure exits 0 with nothing that blocks the user's prompt or tool
   call; the cause is counted in `~/.claude/tej-core/counters.tsv`.
4. **Count the processes.** On Windows each spawned process costs 50 to 100 ms; per-tool-call
   hooks stay in one process where they can (`plugins/tej-core/scripts/outward.sh:12-13`).

| Shape | Allowed? |
|---|---|
| Retry or backoff inside a hook | No |
| A cached result reused across calls (meter's python choice, update check's 24 h throttle) | Yes |
| A hook that blocks on purpose (verify.sh exit 2, outward ask) | Yes, with the reason in the message |

## Resilient

Skills and the scripts a skill runs on the user's request (`plugins/*/skills/*/scripts/**`),
`scripts/validate.py`, installers. Bounded work, a clear error with the cause, no silent catch.

## Both profiles

- Every `except` or `catch` names what it catches and keeps the cause, or carries a comment saying
  why failing open is the contract.
- Timeouts are explicit at every boundary.
