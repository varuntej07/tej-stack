---
spec: BUG-verify-blocks-inflight-rerun
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-hooks.md]
profile: FastFail
created: 2026-12-09
---

# BUG: the Stop gate blocks a session while its own evaluator re-run is still running

## 0. Evidence (before any theory)
- Aura session 14b9a1ae (transcript `~/.claude/projects/C--Users-varun-MobileApps-Aura/14b9a1ae-*.jsonl`,
  UTC): wrote `.context/4-scratchpad/.evaluator-running` at 02:26:22, launched evaluator round 1 at
  02:26:30; after the REJECT, edited `backend/src/handlers/mcp.py` with Edit at 02:32:39 (file mtime
  18:32:42 local); launched round 2 at 02:34:25 without rewriting the marker; `verify.sh` blocked at
  02:34:28 (`verify blocked evaluator_stale`, counters.tsv) on mcp.py, outcome_counters.py and
  aura_reflection.py. User screenshot, 2026-12-09.
- Class size, `~/.claude/tej-core/counters.tsv` joined with each session's transcript
  (2026-12-09 to 2026-12-10): 54 `verify blocked evaluator_stale`; 40 of them came under 30 minutes
  after that same session launched a `tej-core:evaluator` agent whose completion had not arrived
  (sessions dc7b0182, f919ea87, 723d2fbf, 708391a3, 58fdf8e2 x5, 07b10db1, 828128de, dfcc566b,
  a77bcc5f, 993b867e and others). Script output in the session scratchpad `inflight-blocks.txt`.

## 1. Taxonomy (the class, not the reported instance)
| Shape | Example | Today | Wanted | Fix must fire? |
|---|---|---|---|---|
| Re-run launched after fixes, marker not rewritten | 14b9a1ae round 2 | blocked | not blocked while it runs | yes |
| First run launched, model never wrote a marker | a session forgets step 12's marker | blocked | not blocked while it runs | yes |
| Foreground evaluator (Stop only after it returns) | | n/a (no Stop mid-run) | unchanged | no-op |
| Edit after the evaluator launch | fix made while the run is in flight | blocked | blocked (the run never saw it) | MUST NOT release |
| Another session launched an evaluator | B's run, A's unreviewed edit | blocked | blocked | MUST NOT release |
| Launch older than the wait (default 30 min, marker's minutes if written) | evaluator hung | blocked | blocked | MUST NOT release |
| A non-evaluator agent, or a prompt that names the evaluator | Explore agent | not a launch | not a launch | MUST NOT stamp |
| Turn ends on a question to the user mid-build, no run in flight | waiting for a /plugin toggle | blocked | blocked (separate design question) | MUST NOT change |
| Model writes `.evaluator-running` as today | | works | works | unchanged |

Sibling check: one repo (tej-stack). The same marker rule is described in `plugins/tej-core/rules/core.md`
(Evaluator gate) and `skills/{feature,bugfix}/SKILL.md` step 12/7; they keep working because the
marker stays a valid signal.

## 2. ASCII block diagram of the failing path
```
model ─Agent(tej-core:evaluator)─► background run
   │  (step 12: "write .evaluator-running")  X  skipped on round 2
   ▼
Stop ─► verify.sh:91-105 ─► marker newer than every changed file? ─X no (marker is round 1's) ─► block
```

## 3. The story and the root cause
You keep seeing the block while a review is visibly running. Right now the gate learns that a review
is running only from `.evaluator-running`, a file the model has to remember to rewrite each time it
launches the evaluator. A round 1 marker is older than the fixes made after the REJECT, so when the
model launches round 2 and forgets to touch it again, `verify.sh:100-104` sees a changed file newer
than the marker and blocks. 40 of 54 stale blocks in two days were exactly this. What I want to do is
have the hook see the launch itself: the evaluator is started through the Agent tool, and Claude Code
already tells hooks about every tool call. `track.sh` stamps `state/<session>/evaluator-launched`
when this session launches a `tej-core:evaluator`, and `verify.sh` counts a run as in flight from the
newer of that stamp and the marker. The model's marker stays valid but is no longer load-bearing.
Root cause: `verify.sh:91-105` trusts a model-written file for a fact a hook can observe. Rewriting
the skill text harder ("ALWAYS rewrite the marker") would only cover the next prompt the model reads.

## 4. Fix design
- `hooks/hooks.json`: the existing PostToolUse `track.sh` entry's matcher becomes
  `Edit|Write|MultiEdit|NotebookEdit|Agent|Task` (one bash per subagent launch; rare).
- `scripts/track.sh`: when the input's `"subagent_type"` field is `evaluator` or ends in `:evaluator`
  (a structural field, not user text), touch `state/<session>/evaluator-launched` and exit. PostToolUse,
  not PreToolUse, so a launch the user denies never opens the gate.
- `scripts/verify.sh`: the in-flight reference is the newer of `.evaluator-running` and this session's
  `evaluator-launched`; the wait is the marker's minutes when written, else 30, capped at 240.
  In flight still needs the reference to be newer than every changed file. Counted as today
  (`evaluator waiting <n>min`), plus the source: `evaluator waiting <n>min launch|marker`.
| Call | Profile | Timeout | Retries | Fallback | Cancellation |
|---|---|---|---|---|---|
| track.sh on Agent/Task | FastFail | hook 10 s | 0 | no stamp: today's marker rule | n/a |
| verify.sh in-flight check | FastFail | hook 60 s | 0 | marker only | n/a |
- Latency: track.sh already runs per Edit/Write in under 90 ms; adds one run per Agent call. verify.sh
  adds one `-nt` test. Storage: one empty file per session.

## 5. Reproduction
`runs/bug-inflight-repro.log` (scratch git repo, real hook scripts): marker written, round 1 launched,
edit after REJECT, round 2 launched without a new marker, Stop -> `exit=2` blocked. Must-not rows in
the same script; the stamp is absent for an Explore agent whose prompt names the evaluator.

## 6. Non-obvious edge cases
1. A REJECT with no follow-up edit: the stamp stays newer than every changed file, so a turn that ends
   right after a REJECT passes for up to 30 minutes. Same as today's marker; the next edit blocks again.
2. A session working in two repos: the stamp is per session, not per repo, so a launch for repo A also
   holds repo B's older edits open for the wait. Bounded by the wait, and B's edits after the launch
   still block.
3. Sessions started before 0.14.1 have no `state/<session>/start`, but track.sh creates the folder
   on first use, so the stamp works for them after `/reload-plugins`.

## 7. Cross-repo impact and deploy order
Ships inside 0.15.0 (uncommitted). Older installs keep the marker-only rule.

## 8. Acceptance criteria
- [x] Root cause fixed for every "must fire" row; every MUST NOT row unchanged (`runs/bug-inflight-fixed.log`).
- [ ] Symptom observed gone on the real surface: a real session's round 2 Stop not blocked (user, after reload).
- [x] `bash -n` on track.sh and verify.sh; `python scripts/validate.py` (`runs/validate-0.15.0.log`).
- [x] ARCH-tej-core-hooks.md updated; CHANGELOG 0.15.0 entry mentions it.
- [x] `tej-core:evaluator` PASSED (2026-12-09, round 1).
