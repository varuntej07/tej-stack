# ARCH: tej-core hooks

Scope: the five hook events tej-core registers and the scripts behind them: session
orientation, outward-step asks, the meter, and the Stop-time verify gate. Resilience profile:
**FastFail**. Sources: live code read on 2026-12-08, ownership on 2026-12-21; paths relative to `plugins/tej-core/`.

## 1. ASCII Block Diagram
```
SessionStart ─► scripts/orient.sh (10 s) ─► stdout = session context
                  ├─ rules/core.md + ~/.claude/tej-core/rules.md
                  ├─ scripts/update.sh upd_orient ─► newer release? ask once; stale cache ─► update.sh check & (detached)
                  ├─ .context/spotlight.json reminder
                  └─ init'd repo? ─► .session-start stamp, repo map, spec counts
PreToolUse  (Bash|PowerShell) ─► scripts/outward.sh pre  ─► "deny" for read-only shell commands (read guard)
                                                          ─► "ask" JSON for commit/push/tag/pr/release/publish
PostToolUse (Bash|PowerShell) ─► scripts/outward.sh post ─► counter "ran"; state/<session>/touched, receipt
PostToolUseFailure (Bash|PowerShell) ─► scripts/outward.sh fail ─► state/<session>/touched, receipt (no counter)
PostToolUse (Edit|Write|MultiEdit|NotebookEdit|Agent|Task) ─► scripts/track.sh ─► state/<session>/touched, edited, receipt, evaluator-launched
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
3. `outward.sh` parses the hook JSON in one awk process (`:84-170`). First the read guard
   (`read_only()`, `:102-126`): a command that only reads or searches code gets
   `permissionDecision: deny` with a pointer to Read, Grep and Glob, in every mode, counted
   `shell_read denied <word>` (`:197-203`). Otherwise it classifies the outward step, and in
   `auto`, `bypassPermissions` and `dontAsk` only counts (`:215-218`); otherwise returns
   `permissionDecision: ask` (`:222`). `post` counts the run
   (`:205-208`). `post` and `fail` also record the files the command wrote (`claim_files`, `:40-74`).
4. `meter.sh` caches the python choice in `~/.claude/tej-core/python` and execs `meter.py -I`
   (`meter.sh:6-16`); no python is counted once (`:17-25`). `meter.py:main` (`:115`) skips
   subagents (`:120`), reads only new transcript bytes (`read_new`, `:52`), and prints one meter
   line (`:164`).
5. `verify.sh` runs only in an init'd repo with a session stamp (`:14-25`), collects source files,
   specs and memory files newer than the stamp (`:27-48`), keeps only the ones this session wrote
   (`:50-102`), greps their added lines for silent catches, `*_ENABLED` and AI trailers
   (`:104-128`), enforces the evaluator receipt and the in-flight wait (`:130-202`), checks its own
   specs for open boxes (`:204-211`), and never blocks twice in a row (`:222-226`).

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| orient.sh update block | ~10-20 | orient avg 284 ms up to date, 278 ms offering, 291 ms with a stale cache, vs 271 ms with checks off; 10 runs each, Windows Git Bash (`runs/orient-timing.log`) | `~/.tej-stack/*` (builtin reads) | offered file, counters | 24 h version cache |
| orient.sh | well under 10000 | was 31 s with ~260 specs before 0.12.0 fix (`orient.sh:8-10`) | config, specs | stamp, counters | none |
| outward.sh per shell call | low hundreds | 1.5 s with ~25 processes before the one-awk rewrite (`outward.sh:19-22`); unchanged when no file is named; else one `git status`, one `find` and one awk after it, about 0.4 s on Aura-Desktop (`runs/verify-gate-timing.log`) | hook JSON, config | counters, `touched` | none |
| meter per tool call | ~300 | ~300 ms (README) | new transcript bytes | `state/<session>/meter.json` | offsets |
| verify.sh per Stop | under 60000 | Aura-Desktop, 87 dirty paths (`runs/verify-gate-timing.log`, second block): 1.4 s for a session that wrote none of them (was 11 s), 10 to 14 s for the author of 40 files (was 15 to 20 s; two git calls per owned file) | git diff, specs, `state/*/touched` | counters | none |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| every hook | FastFail | hooks.json | 0 | exit 0, counted | host kills at timeout | verify: reasons on stderr; outward: ask reason; read guard: deny reason naming the word and Read/Grep/Glob |
| update.sh check (detached from orient) | FastFail | curl --max-time 3; lock stale after 60 s | 0; next try after 1 h | cache `failed:<reason>`, no offer, counted `update check_failed` | ends with curl | none shown (silent by design) |
| update.sh yes/always (`claude plugin` calls, run by the model) | Resilient | `timeout 120` per call when present (said when absent); offer asks for a 600 s shell timeout | 0 | per-plugin result; on failure the commands to run by hand, counted `update failed <reason>` | user interrupt | "Marketplace update failed: <cause>", "<plugin>: update failed: <cause>", "the claude command is not on this shell's PATH" |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- A repo that never ran init is never blocked (`verify.sh:17`); pre-existing uncommitted work
  never blocks a session that did not touch it (`verify.sh:4-8`, `:35-37`).
- Hook scripts exit 0 on their own failure; `meter.py` counts `meter failed <reason>`.
- `tej-core.json` keeps each key on one line; hooks read it without a JSON parser (`config.sh:2-10`).
- outward asks, never denies, for outward steps; a repo may add commands, never remove built-ins
  (`outward.sh:7-10`). The read guard is the one deny: every segment a read or neutral word,
  nothing written (`read_only()`, `outward.sh:102-126`). MUST NOT: builds, tests, git, edits in
  place (`sed -i` anywhere, `awk -i`), `find -delete/-exec`, aggregating pipelines (sort, uniq,
  wc, so the counters command runs), redirects to a file, Bash `type`/`dir`, Get-ChildItem on
  provider paths (BUG-shell-read-flood.md taxonomy, `runs/shell-read-guard.log`, 38 cases).
- Rules go to every model; no per-model-tier rule split (reverted in 0.12.2).
- MUST NOT: verify must not fire on a spec untouched this session (`verify.sh:39-40`, `:204-211`).
- Ownership (BUG-verify-blames-shell-edits, replaces the 0.14.1 rule of BUG-verify-cross-session-edits):
  verify.sh judges a source file, spec or memory file only when `state/<session>/touched` says THIS
  session wrote it: `<epoch>\t<path>` from an Edit/Write (track.sh), or
  `<epoch>\t<path>\tshell\t<started>` from a shell command (outward.sh). No record: dropped, counted
  `verify skipped not_mine`. The PASS is timed against my own last write, never the file's mtime.
  - Shell writes are observed, not inferred. When a command's text holds a source, spec, script or
    receipt name, `outward.sh pre` leaves `pre-<tool_use_id>` holding the time; post or fail runs one
    `git status`, keeps files whose mtime is not older than that stamp or whose ctime is newer (one
    `find -cnewer`: `mv` and `cp -p` keep the old mtime), and
    `claim.awk` keeps those the command names, itself or in a script or patch file outside the repo's
    own code. Folders written before the name must
    agree, so `src/x/a.ts` or another worktree's `src/a.ts` does not claim `src/a.ts`.
  - verify.sh cancels a shell claim when another session logged an Edit/Write of that file while the
    command ran. `started` is the pre stamp, never NOW minus `duration_ms`: a wait for approval or a
    late hook would hide that Edit. Two shell commands naming one file at once: both sessions answer for it.
  - A receipt written with Write or by a shell command stamps `state/<session>/receipt.<repo key>`.
  - Paths are compared as real paths (`real_path_to`, `cd -P`): links, junctions, `%TEMP%` vs `/tmp`.
  - `edited` (paths only) is still written: sessions on an older tej-core match its lines exactly.
  Why not timing alone: with four sessions in one repo, 30 of 40 changed files fell inside several
  sessions' shell calls. Why not mtime at the Stop: a later rewrite of the file hides the first write.
  MUST NOT: block on another session's, the user's or another tool's edit; let another session's
  PASS, or a PASS in another repo, release this one's edits. Known: a command that changes a file
  neither it nor its script names (`cargo fmt`) and writes made after a background command returns
  have no owner, nor does an edit by a script that was deleted before the command ended or saved inside
  the repo; a save by the user or an untracked tool, between a command naming that file being issued
  (its wait for approval included) and it finishing, is claimed as mine, and a permission or attribute
  change (`chmod`, a backup or sync tool) counts as a save, because the test is ctime; a patch run from
  a subfolder (`cd app && patch -p1`) is not recognised. `.evaluator-running` is one
  file per repo, so another session's marker can still release mine; it cannot shorten my own launch,
  whose minutes track.sh and outward.sh copy to `state/<session>/evaluator-wait`. Suite: `python scripts/test_verify_gate.py`.
- PostToolUse fires only for a shell command that exited 0; a non-zero exit fires PostToolUseFailure.
  All three tool events carry `tool_use_id`, a background call returns in about 11 ms, and a subagent's
  calls carry the parent's `session_id` (probed on Claude Code 2.1.353, 2026-12-21).
- `awk -v` reads a backslash as an escape: pass paths with forward slashes (`outward.sh:27`).
- Evaluator in flight (BUG-verify-blocks-inflight-rerun): track.sh stamps
  `state/<session>/evaluator-launched` when this session's Agent/Task call has `subagent_type`
  `evaluator` or `*:evaluator` (PostToolUse, so a denied launch stamps nothing). verify.sh
  (`still_running`) counts a run in flight from my own launch, for the minutes I declared
  (`state/<session>/evaluator-wait`) or 30; failing that, from the shared `.evaluator-running`, for the
  minutes on its first line or 30. Capped at 240, and only while newer than my last source edit; counted `evaluator waiting <n>min launch|marker`.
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
