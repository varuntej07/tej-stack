---
spec: BUG-verify-cross-session-edits
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-hooks.md]
profile: FastFail
created: 2026-12-09
---

# BUG: the Stop gate blocks a session on another session's edits

Its ownership rule was replaced on 2026-12-21 by BUG-verify-blames-shell-edits (0.16.1).

Approved by the user in chat on 2026-12-09 ("yes go ahead") after the explanation.

## Symptom
In aura-desktop on 2026-12-09, session 993b867e (browser counters, tej-stack ledger) was blocked by
`verify.sh` three times for `src-tauri/src/uia/{span,anchor,mod,worker}.rs`, which only a parallel
dictation session (BUG-dictation-observer-anchor-rate) edited. Evidence, `~/.claude/tej-core/counters.tsv`
for 2026-12-09: 25 `verify blocked evaluator_stale` and 18 `verify released evaluator_stale` across
all sessions; this session alone has 3 blocks at 20:49, 21:09 and 21:10 UTC, none for its own files.
The shared receipt `.context/4-scratchpad/.evaluator-passed` switched from this session's
SPEC-browser-injection-counters to the other session's BUG spec mid-session.

## Root cause
1. `verify.sh:27-29` takes every dirty source file newer than `.session-start` as "this session's
   edits"; it never asks who wrote them.
2. `orient.sh:64-70` keeps ONE `.session-start` per repo, so a second session starting re-touches it
   and moves the first session's window.
3. `verify.sh:60,85` uses one `.evaluator-passed` per repo: session B's PASS refreshes its mtime and
   so marks session A's unreviewed edits as reviewed (a silent false pass, the worse half).

## Taxonomy
| Shape | Example | Wanted | Fires? |
|---|---|---|---|
| Own Edit/Write after own PASS | this session edits mod.rs after its receipt | block, stale | yes |
| Own source edit, no PASS | first edit, no receipt | block, missing | yes |
| Own edit through the shell (`sed -i`, python) | VERSION bump script | still judged (mtime) | yes |
| Other session's Edit/Write in same repo | dictation session edits anchor.rs | not this session's | MUST NOT |
| Other session's PASS after own unreviewed edit | B writes receipt after A edits | A still stale | MUST NOT release |
| Second session starts mid-session | B's orient touches the repo stamp | A's window unchanged | MUST NOT move |
| Both sessions edit the same file | A and B both touch mod.rs | judged for both | yes |
| Session started before 0.14.1 (no per-session stamp) | resumed old session | falls back to repo stamp | yes, old behavior |
| Edit outside the repo | an Edit in ~/.claude | ignored (not in git diff) | MUST NOT |

## Fix
- `scripts/track.sh` (new), PostToolUse `Edit|Write|MultiEdit|NotebookEdit`: appends the normalized
  `file_path`/`notebook_path` to `~/.claude/tej-core/state/<session>/edited`; a write to a repo's
  `.context/4-scratchpad/.evaluator-passed` also stamps `state/<session>/receipt.<repo key>` for
  that repo only. Bash builtins only: one bash process per edit, no child on bash 4+ (one `tr` on
  macOS bash 3.2, one `mkdir` per session). Measured: under 90 ms per call on Windows Git Bash
  including the smoke harness's own `cygpath` (evaluator measured 340 ms for the first version
  with nine children). Exit 0 always. No counter per call; verify counts the outcome (below).
- `orient.sh`: also writes `state/<session>/start` (kept on resume and compact).
- `config.sh`: `norm_path` (lowercase, `\` to `/`, `/c/` to `c:/`), shared by both scripts.
- `verify.sh`: window starts at `state/<session>/start` when present, else the repo stamp; drops a
  changed file that another session's `edited` (modified since this session started) lists and
  this session's does not, counted `verify skipped other_session`; times the PASS from this
  session's stamp for this repo; without one, the shared receipt counts only if no other session's
  stamp for this repo is as new as it (else `evaluator_missing`: "the last PASS here was another
  session's"); a session from before 0.14.1 keeps the shared receipt.
- Still shared by design (no tool record): a shell-written receipt, and a shell edit to a file
  another session edited with Edit (judged only by that session while it runs). The 7-day state
  sweep (`orient.sh:25`) reads folder mtime, so a week-long session can lose its state and fall
  back to 0.14.0 behavior.

## Outcome counters
`verify passed source_edits`, `verify blocked <kind>`, `verify released <kind>` (existing) plus
`verify skipped other_session` (new, once per Stop that dropped any file). The fix works when
`blocked evaluator_stale` for files the session never touched goes to 0 while `skipped
other_session` shows the cases it absorbed.

## Blast radius
| File | Runs under it | State it changes | Who reads it |
|---|---|---|---|
| `scripts/track.sh` (new) | every Edit/Write/MultiEdit/NotebookEdit call | `state/<session>/edited`, `receipt` | verify.sh |
| `hooks/hooks.json` | every session | registers track.sh | Claude Code |
| `scripts/orient.sh` | SessionStart | `state/<session>/start` | verify.sh |
| `scripts/config.sh` | every hook | none (adds `norm_path`) | track.sh, verify.sh |
| `scripts/verify.sh` | Stop | counters only | the user's turn end |
Failure of any piece falls back to the 0.14.0 behavior, never to an unblocked session it should block,
except a shell-written receipt, which still uses the shared file as before.

## Verification
- `bash -n` on the four scripts; `python scripts/validate.py`.
- Smoke runs with piped hook JSON: track.sh with a Windows `file_path`; verify.sh in a scratch git
  repo with two fake sessions (one edited file each) shows only the own file judged.

## Acceptance
- [x] Smoke runs recorded in `.context/4-scratchpad/runs/verify-cross-session.log`.
- [x] MUST NOT rows shown in the smoke run: other session's file dropped both ways, own shell edit kept, another session's later PASS does not release own edit (both with an own receipt and with none, evaluator Case 1), and a receipt written in another repo does not release this repo's edit (Case 2). Not exercised there: an Edit outside the repo (excluded by `git diff`, unchanged code) and the pre-0.14.1 fallback (unchanged code path when `state/<session>/start` is absent).
- [x] ARCH-tej-core-hooks.md updated; CHANGELOG 0.14.1; five manifests and VERSION; `validate.py` green (`runs/validate-0.14.1.log`).
- [x] `tej-core:evaluator` PASSED (2026-12-09, round 2).
- [ ] Observed in a real two-session aura-desktop run (user).
