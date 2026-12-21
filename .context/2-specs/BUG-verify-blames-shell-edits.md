---
spec: BUG-verify-blames-shell-edits
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-hooks.md]
profile: FastFail
created: 2026-12-21
---

# BUG: the Stop gate blocks a session on files another session changed through the shell

Approved by the user in chat on 2026-12-21 ("yes build it, but make sure it works").

## 0. Evidence (before any theory)
Full output: `.context/4-scratchpad/runs/verify-shell-edit-evidence.log`.
- Aura-Desktop, 2026-12-21 UTC. Session ec759340 changed `elapsed.ts` (18:33), `BrowserAgentPage.tsx`
  (18:42) and `CompanionPage.tsx` (18:43) with Node patch scripts run through Bash. `verify.sh` blocked
  e460e232 (18:36:26, 18:37:38, 18:43:20), f2152d68 (18:36:43) and 060a7bf3 (18:37:11) for them. None
  of those three sessions wrote the files. No `state/*/edited` log lists any of the three files.
- Installed version is 0.16.0, so the 0.14.1 cross-session fix was active.
- 198 `evaluator_stale` blocks from 2026-12-10 to 2026-12-21, from transcripts including subagents:
  57 list only files the blocked session never edited or named in a shell command; 134 list a file it
  edited; 7 list a file it only named in the shell. On 2026-12-21: 11 of 12 are the first kind.
- Of the 134: 30 edited after the session's own PASS, 98 with no own PASS found, 5 where every own
  Edit/Write came before its own PASS, 1 unclear.

## 1. Taxonomy
| Shape | Example | Today | Wanted | Fix must fire? |
|---|---|---|---|---|
| Other session's shell edit | ec759340's patch scripts | blocked | not judged here | yes |
| Hand edit, Codex, or any untracked writer | user saves in an IDE | blocked | not judged | yes |
| Other session edits a file after my PASS on it | both touched one file | blocked | my last touch vs my PASS | yes |
| Other session closes a spec with open boxes, or writes a memory file | `verify.sh:150-167` | blocked | not judged here | yes |
| Shared receipt names another session's spec | `receipt_missing_spec` | blocked | read only my own receipt | yes |
| Own Edit/Write after own PASS, or with no PASS | | blocked | blocked | MUST NOT change |
| Own shell edit that names the file | `sed -i x.ts`, a heredoc patch | blocked | blocked | MUST NOT release |
| Own failed shell command that still wrote a named file | patch, then a failing test | blocked | blocked | MUST NOT release |
| I name a file in `stat`/`git diff`, another session wrote it earlier | 060a7bf3 at 18:37:15 | blocked | not mine | MUST NOT claim |
| Another session's PASS | | does not release mine | same | MUST NOT release |

Sibling check: one repo. All five rows are in `verify.sh`.

## 2. ASCII block diagram of the failing path
```
session A ─Bash: node patch.mjs─► elapsed.ts      outward.sh post: records nothing  X
session B ─Stop─► verify.sh:32 all dirty files newer than B's start
                    └─► :38-54 drop those in another session's `edited` ─► not listed ─► B is blamed  X
```

## 3. Root cause
`verify.sh:32-54` treats every dirty file as this session's unless another session is on record for it.
Only Edit/Write leave a record (`track.sh:26-30`), so every other writer's work lands on whichever
session stops next. 0.14.1 listed this as "still shared by design". Recording A's shell edits alone
would fix the reported case but still blame B for hand edits and Codex.

Rejected on live data: shell time windows alone. 30 of the listed files fell in several sessions'
windows, and "shortest window wins" gave `elapsed.ts` to e460e232.

## 4. Fix design
Flip the default: judge a file only when there is a record that THIS session wrote it. Built in two
rounds; round 1 inferred shell writes from a padded time window at the Stop, and the evaluator broke it
(section 9). As built:
- `outward.sh pre`: if the command text holds a source, spec, script or receipt name, leave
  `state/<session>/pre-<tool_use_id>` holding the time.
- `outward.sh post`, and `fail` (new `PostToolUseFailure` hook): one `git status`, keep files whose
  mtime is not older than the stamp or whose ctime is newer, and `claim.awk` keeps those the command names, itself or in a scratch
  script or patch file it used.
  They go to `touched` with the time. A receipt named and written this way is this session's PASS.
- `track.sh`: Edit/Write also go to `touched` with the time. `edited` keeps its format for sessions
  still on 0.16.0, which match its lines exactly.
- `verify.sh`: judges only files in `touched`; cancels a shell claim when another session logged an
  Edit/Write of the file while the command ran; compares my last write with my own PASS; the same test
  for specs, memory files and the receipt; my own evaluator launch waits the minutes I declared,
  kept in `state/<session>/evaluator-wait`, whatever another session writes to the marker.
- Paths are compared as real paths, and the repo root is found the way verify.sh finds it.
| Call | Profile | Timeout | Retries | Fallback | Cancellation |
|---|---|---|---|---|---|
| outward.sh post recording | FastFail | hook 10 s | 0 | no record: file not judged | host kill |
| verify.sh ownership | FastFail | hook 60 s | 0 | no record: file not judged | host kill |
- Latency (`runs/verify-gate-timing.log`, Stop times in its second block): nothing for a command that names no file; about 0.4 s
  after one that does. The Stop: on Aura-Desktop with 87 dirty paths,
  1.4 s for a session that wrote none of them (was 11 s), 10 to 14 s for the author (was 15 to 20 s).
  Storage: one line per written file and one small stamp per call, removed after an hour or 7 days.
- Probed on real hooks (Claude Code 2.1.353, `claude -p`): a non-zero exit fires `PostToolUseFailure`
  only; all three events carry `tool_use_id`; a background call returns after 11 ms; a subagent's calls
  carry the parent's `session_id`.
- Found while testing: `outward.sh` passed `CLAUDE_PROJECT_DIR` to `awk -v`, which reads `C:\repo` as
  escapes, so the config never opened with a backslash path (`outward_commands` was off too). Fixed.

### Outcome counters
`verify skipped not_mine` (once per Stop that dropped a file), `verify failed ownership`, `shell_edit
untracked no_id|no_stamp`, `shell_edit failed git|find|claim`; `verify blocked|released|passed` as before.
The fix works when blocks list only files the blocked session wrote.

## 5. Reproduction
By inspection, section 0. Same rule on the live dirty files (`named` in the log): 35 named by ec759340,
2 more in its Edit log, 2 owned by nobody, 0 given to a wrong session.

After the fix:
- `runs/verify-gate-suite.log`: `scripts/test_verify_gate.py`, 69 rows through the real scripts. New:
  69 right. 0.16.0: 22 wrong. Same suite on Debian with mawk (`verify-gate-linux-mawk.log`, 67), with the
  awk macOS ships (`verify-gate-bwk-awk.log`, 67) and on bash 3.2 (`verify-gate-bash32.log`, 67); the
  other two rows need Windows.
- `runs/verify-shell-edits-replay.log`: 429 real Aura-Desktop tool calls from 8 sessions, on the code before the
  last candidate-test change (round 3),
  against a temporary copy of the git data at 58db914 (the sessions had committed by then), the shared
  marker ignored: 48 of 49 changed files to the right session, 1 to nobody, 0 wrong. c23de0cc and
  f2152d68 blocked for their own files; no session blocked for another's.
- `runs/verify-shell-edits-real-sessions.log`: two real Claude sessions in one repo, B idle while A
  patches a file through the shell. 0.16.0: B blocked. This build: B `skipped not_mine`, A blocked.

## 6. Non-obvious edge cases
1. A command that changes a file neither it nor its script names (`cargo fmt`) leaves no record. A file
   recorded earlier stays mine; the reformat itself is not seen as a new edit.
2. A background command is covered only until its tool call returns; later writes have no owner.
3. The user, or a tool with no record, saves a file between my command naming that same file being issued
   and it finishing: I am blamed. That window includes the time the command waits for approval, which can
   be minutes in `default` mode. A permission or attribute change to the file (`chmod`, a backup or sync
   tool) counts as a save, because the test is ctime. Another session's Edit/Write in it is recognised and not blamed on me.
   Nothing on disk says who wrote a file. For the user to accept.
4. An edit made by a script saved earlier leaves no record when the script is deleted before the command
   ends (`python apply.py && rm apply.py`) or sits inside the repo's own code; nor
   does a patch run from a subfolder (`cd app && patch -p1`). For the user to accept.
5. Two sessions naming the same file in shell commands at the same moment: both are judged.
6. If another session adds a banned pattern to a file I also edited, I am blocked for it: the check
   reads the whole file's diff. Unchanged from 0.16.0.
7. `.evaluator-running` is shared, so another session's marker can release mine. Unchanged.
8. Non-ASCII file names are not judged (`verify.sh` reads git's quoted paths). Unchanged.

## 7. Cross-repo impact and deploy order
tej-core only, patch release. Open sessions need `/reload-plugins`.

## 8. Acceptance criteria
- [x] Every "must fire" row fixed and every MUST NOT row unchanged, in a two-session smoke run of the real hooks.
- [x] Failure event and `duration_ms` confirmed from real hook input.
- [x] `bash -n` on changed scripts; `python scripts/validate.py`.
- [x] ARCH-tej-core-hooks.md updated; the "still shared, by design" line removed.
- [x] `tej-core:evaluator` PASSED (2026-12-21, round 4).
- [ ] Observed in real parallel Aura-Desktop sessions: no block on another session's files.

## 9. Evaluator round 1 (REJECTED, 2026-12-21)
Eight findings, one root: a write was inferred from mtimes at the Stop instead of observed when it
happened. Lost own edits (a later rewrite, a subfolder session, `$(...)/`, `~/`, `..`, `$id` routes,
junctions), false claims (naming a file just after another session wrote it, the same for the receipt),
an awk failure counted as healthy, and another session's marker shortening my wait. Each is a row in
`scripts/test_verify_gate.py` (`r1_` to `r8_`), except the awk failure, counted `verify failed ownership`.

## 10. Evaluator round 2 (REJECTED, 2026-12-21)
Five findings: another session's Edit blamed on me when my command waited or its hook was late; another
session's marker written after my launch shortening my wait; patch heredocs, `mv` and `cp -p` not
recognised; the README and case 3 understating the remaining window. Fixed as rows `r9_` to `r12_`; the
two script shapes that stay uncovered are case 4.

## 11. Evaluator round 3 (REJECTED on text only, 2026-12-21)
No code defect. The in-flight rule in ARCH was the old one, the timing log's two blocks were not labelled,
and case 3 did not say that a permission change counts as a save. All corrected; a failing `find` is now
counted.
Rerunning the suite then showed random misses on Linux: a write in the same clock tick as the stamp was
not "newer" (145 of 400 back to back, 0 of 200 at 20 ms apart). Same instant now counts as changed on
bash 4+ (row `r13_`). Still missed in that one tick, a few ms after the hook
returns: any write on bash 3.2, and `mv` or `cp -p` everywhere.

## 12. Evaluator round 4 (PASSED, 2026-12-21)
Open, not blocking: a file dated in the future counts as changed for any command naming it (0.16.0 also
blocks there); `shell_edit failed find` is counted only when `find` saw nothing at all; bash 4.0 to 4.x
were not tested for sub-second `-nt`. Still for the user: accept cases 3 and 4, reload every session,
and observe parallel Aura-Desktop sessions; run the suite on a real Mac.
