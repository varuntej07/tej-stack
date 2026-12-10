# ARCH: tej-core hooks

Scope: the four hook events tej-core registers and the scripts behind them: session
orientation, outward-step asks, the meter, and the Stop-time verify gate. Resilience profile:
**FastFail**. Sources: live code read on 2026-12-08; paths relative to `plugins/tej-core/`.

## 1. ASCII Block Diagram
```
SessionStart ─► scripts/orient.sh (10 s) ─► stdout = session context
                  ├─ rules/core.md + ~/.claude/tej-core/rules.md
                  ├─ .context/spotlight.json reminder
                  └─ init'd repo? ─► .session-start stamp, repo map, spec counts
PreToolUse  (Bash|PowerShell) ─► scripts/outward.sh pre  ─► "deny" for read-only shell commands (read guard)
                                                          ─► "ask" JSON for commit/push/tag/pr/release/publish
PostToolUse (Bash|PowerShell) ─► scripts/outward.sh post ─► counter "ran"
PostToolUse (Edit|Write|MultiEdit|NotebookEdit) ─► scripts/track.sh ─► state/<session>/edited, receipt
PostToolUse (all)             ─► scripts/meter.sh ─► meter.py ─► "[tej-core meter]" additionalContext
Stop ─► scripts/verify.sh (60 s) ─► exit 2 + reasons, or exit 0
All ─► scripts/config.sh: count() ─► ~/.claude/tej-core/counters.tsv
```

## 2. End-to-End User Data Flow
1. `hooks/hooks.json` registers the events and timeouts (SessionStart 10 s, Stop 60 s, the rest 10 s).
2. `orient.sh` prints the rules (`:16-22`), drops state folders older than 7 days, prints the
   spotlight reminder, then exits early with the "not set up" line when `cfg_find` finds no
   `.context/tej-core.json` (`:56-61`). In an init'd repo it touches
   `.context/4-scratchpad/.session-start` (kept on resume and compact), prints the orientation
   (`:73`) and spec counts from one awk pass (`orient.sh:6-10` explains why one awk).
3. `outward.sh` parses the hook JSON in one awk process (`:30-91`). First the read guard
   (`read_only()`, `:31-55`): a command that only reads or searches code gets
   `permissionDecision: deny` with a pointer to Read, Grep and Glob, in every mode, counted
   `shell_read denied <word>` (`:101-107`). Otherwise it classifies the outward step, and in
   `auto`, `bypassPermissions` and `dontAsk` only counts (`:120-123`); otherwise returns
   `permissionDecision: ask` (`:126`). `post` counts the run (`:109-112`).
4. `meter.sh` caches the python choice in `~/.claude/tej-core/python` and execs `meter.py -I`
   (`meter.sh:6-16`); no python is counted once (`:17-25`). `meter.py:main` (`:115`) skips
   subagents (`:120`), reads only new transcript bytes (`read_new`, `:52`), and prints one meter
   line (`:164`).
5. `verify.sh` runs only in an init'd repo with a session stamp (`:12-17`), collects source
   files newer than the stamp by `source_extensions` (`:19-29`), greps added lines for silent
   catches, `*_ENABLED` and AI trailers (`:40-49`), enforces the evaluator receipt and the
   `.evaluator-running` wait (`:57-96`), checks specs edited this session for open boxes
   (`:100-106`), and never blocks twice in a row (`:125-130`).

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| orient.sh | well under 10000 | was 31 s with ~260 specs before 0.12.0 fix (`orient.sh:8-10`) | config, specs | stamp, counters | none |
| outward.sh per shell call | low hundreds | 1.5 s with ~25 processes before the one-awk rewrite (`outward.sh:12-13`) | hook JSON, config | counters | none |
| meter per tool call | ~300 | ~300 ms (README) | new transcript bytes | `state/<session>/meter.json` | offsets |
| verify.sh per Stop | under 60000 | unmeasured | git diff, specs | counters | none |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| every hook | FastFail | hooks.json | 0 | exit 0, counted | host kills at timeout | verify: reasons on stderr; outward: ask reason; read guard: deny reason naming the word and Read/Grep/Glob |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- A repo that never ran init is never blocked (`verify.sh:15`); pre-existing uncommitted work
  never blocks a session that did not touch it (`verify.sh:4-6`, `:27-29`).
- Hook scripts exit 0 on their own failure; `meter.py` counts `meter failed <reason>`.
- `tej-core.json` keeps each key on one line; hooks read it without a JSON parser (`config.sh:2-10`).
- outward asks, never denies, for outward steps; a repo may add commands, never remove built-ins
  (`outward.sh:7-9`). The read guard is the one deny: every segment a read or neutral word,
  nothing written (`read_only()`, `outward.sh:31-55`). MUST NOT: builds, tests, git, edits in
  place (`sed -i` anywhere, `awk -i`), `find -delete/-exec`, aggregating pipelines (sort, uniq,
  wc, so the counters command runs), redirects to a file, Bash `type`/`dir`, Get-ChildItem on
  provider paths (BUG-shell-read-flood.md taxonomy, `runs/shell-read-guard.log`, 38 cases).
- Rules go to every model; no per-model-tier rule split (reverted in 0.12.2).
- MUST NOT: verify must not fire on a spec untouched this session (`verify.sh:98-102`).
- Parallel sessions in one repo (BUG-verify-cross-session-edits): `track.sh` logs each Edit/Write
  path (normalized by `config.sh` `norm_path_to`, builtins only) to `state/<session>/edited`, and
  a write to a repo's `.evaluator-passed` stamps `state/<session>/receipt.<repo key>`; one bash per
  edit, under 90 ms measured. `orient.sh` writes `state/<session>/start`. `verify.sh` judges from
  that start, drops a file another session's `edited` (newer than this start) lists and this
  one's does not (`verify skipped other_session`), and times the PASS from this session's stamp
  for this repo; with none, a shared receipt another session stamped at least as recently is
  theirs (`evaluator_missing`). MUST NOT: block on another session's Edit/Write; let another
  session's PASS, or a PASS in another repo, release this one's edits. Still shared, by design: a
  shell-written receipt, a shell edit to a file another session edited with Edit, and a session
  started before 0.14.1 (repo stamp). The 7-day sweep reads folder mtime.
