# ARCH: tej-core hooks

Scope: the four hook events tej-core registers and the scripts behind them: session
orientation, outward-step asks, the meter, and the Stop-time verify gate. Resilience profile:
**FastFail**. Sources: live code read on 2026-12-08; paths relative to `plugins/tej-core/`.

## 1. ASCII Block Diagram
```
SessionStart ─► scripts/orient.sh (10 s) ─► stdout = session context
                  ├─ rules/core.md + ~/.claude/tej-core/rules.md
                  ├─ scripts/update.sh upd_orient ─► newer release? ask once; stale cache ─► update.sh check & (detached)
                  ├─ .context/spotlight.json reminder
                  └─ init'd repo? ─► .session-start stamp, repo map, spec counts
PreToolUse  (Bash|PowerShell) ─► scripts/outward.sh pre  ─► "deny" for read-only shell commands (read guard)
                                                          ─► "ask" JSON for commit/push/tag/pr/release/publish
PostToolUse (Bash|PowerShell) ─► scripts/outward.sh post ─► counter "ran"
PostToolUse (Edit|Write|MultiEdit|NotebookEdit|Agent|Task) ─► scripts/track.sh ─► state/<session>/edited, receipt, evaluator-launched
PostToolUse (all)             ─► scripts/meter.sh ─► meter.py ─► "[tej-core meter]" additionalContext
Stop ─► scripts/verify.sh (60 s) ─► exit 2 + reasons, or exit 0
All ─► scripts/config.sh: count() ─► ~/.claude/tej-core/counters.tsv
```

## 2. End-to-End User Data Flow
1. `hooks/hooks.json` registers the events and timeouts (SessionStart 10 s, Stop 60 s, the rest 10 s).
2. `orient.sh` prints the rules (`:16-22`), drops state folders older than 7 days, prints the
   spotlight reminder, then exits early with the "not set up" line when `cfg_find` finds no
   `.context/tej-core.json` (`:60-66`). In an init'd repo it touches
   `.context/4-scratchpad/.session-start` (kept on resume and compact), prints the orientation
   (`:83`) and spec counts from one awk pass (`orient.sh:6-10` explains why one awk).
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
| orient.sh update block | ~10-20 | orient avg 284 ms up to date, 278 ms offering, 291 ms with a stale cache, vs 271 ms with checks off; 10 runs each, Windows Git Bash (`runs/orient-timing.log`) | `~/.tej-stack/*` (builtin reads) | offered file, counters | 24 h version cache |
| orient.sh | well under 10000 | was 31 s with ~260 specs before 0.12.0 fix (`orient.sh:8-10`) | config, specs | stamp, counters | none |
| outward.sh per shell call | low hundreds | 1.5 s with ~25 processes before the one-awk rewrite (`outward.sh:12-13`) | hook JSON, config | counters | none |
| meter per tool call | ~300 | ~300 ms (README) | new transcript bytes | `state/<session>/meter.json` | offsets |
| verify.sh per Stop | under 60000 | unmeasured | git diff, specs | counters | none |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| every hook | FastFail | hooks.json | 0 | exit 0, counted | host kills at timeout | verify: reasons on stderr; outward: ask reason; read guard: deny reason naming the word and Read/Grep/Glob |
| update.sh check (detached from orient) | FastFail | curl --max-time 3; lock stale after 60 s | 0; next try after 1 h | cache `failed:<reason>`, no offer, counted `update check_failed` | ends with curl | none shown (silent by design) |
| update.sh yes/always (`claude plugin` calls, run by the model) | Resilient | `timeout 120` per call when present (said when absent); offer asks for a 600 s shell timeout | 0 | per-plugin result; on failure the commands to run by hand, counted `update failed <reason>` | user interrupt | "Marketplace update failed: <cause>", "<plugin>: update failed: <cause>", "the claude command is not on this shell's PATH" |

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
- Evaluator in flight (BUG-verify-blocks-inflight-rerun): track.sh stamps
  `state/<session>/evaluator-launched` when this session's Agent/Task call has `subagent_type`
  `evaluator` or `*:evaluator` (PostToolUse, so a denied launch stamps nothing). verify.sh counts a
  run in flight from the newer of that stamp and `.evaluator-running`, for the marker's minutes or
  30, only while it is newer than every changed file; counted `evaluator waiting <n>min launch|marker`.
  Why: 40 of 54 stale blocks on 2026-12-09/10 hit while the session's own re-run was running and the
  model had not rewritten the marker. MUST NOT release: an edit after the launch, another session's
  launch, a launch older than the wait. Known: a turn ending right after a REJECT with no new edit
  passes for up to the wait, as with the marker; one session in two repos shares one stamp.
- Update prompt (SPEC-update-prompt, `scripts/update.sh`): orient sources it and calls `upd_orient`
  before the repo checks, so it runs in every repo. State in `~/.tej-stack/`, shared with
  `tej-stack/bin/check-update.sh`: `last-update-check` (`<epoch> <version>` or `<epoch> failed:<reason>`;
  24 h after a good fetch, 1 h after a failed one), `update-mode` (`never`, `always <epoch>`),
  `update-snoozed`, `update-offered`, `just-upgraded-from`. The fetch runs detached with every fd
  closed (a child holding stdout would make the 10 s hook wait); `check.lock` and `update-offered`
  are created with noclobber so parallel sessions fetch once and ask once per 12 h. Offers only on
  `source: startup`. MUST NOT offer: up to date, local ahead, failed check, resume, compact, clear
  or empty input, snoozed version, `never`, `always` under 3 days. The model runs
  `update.sh yes|always|later|never` on the user's answer; `always` is saved only after an update
  that worked. "Always" does not yet write Claude Code's auto-update flag; it points to `/plugin`.
  Known rare races: a 12 h-old `update-offered` or a 60 s-old `check.lock` removed by two sessions
  at once can give one duplicate offer or fetch.
