---
spec: SPEC-checks-did-real-work
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-skills.md, ARCH-packaging.md]
profile: Resilient
created: 2026-12-15
---

# SPEC: Evaluator check 12, checks did real work

Borrowed from NVIDIA's WeaveLayer paper (arXiv 2612.03253, sections 4.7 and 5.5): a check must
show it did real work, and must fail when run on deliberately broken code. Approved by the user
in chat on 2026-12-15 ("Okay. Go ahead and open a PR and follow the instructions."), answering
the proposal to build this first.

## Build gate
1. Pain + evidence: the evaluator's check 9 asks that tests and evals ran and reads a log's last
   lines, but a suite that collected nothing also ends `exit=0`, and a new assertion that compares
   two empty lists passes. WeaveLayer reports both happening under an agent reviewer: 16 of 16
   "bitwise" matches on empty token lists, and a test selector reporting zero new failures while
   a selected file was skipped. Nothing in `agents/evaluator.md` fails either shape today.
2. Smallest test: one core check in `agents/evaluator.md`, one clause each in `feature` and
   `bugfix` telling the session to record the proof the check reads. Markdown only.
3. Kill metric: compound reports check 12's counts like every core id. On 2027-02-15 the user
   decides: keep it if the ledger in aura-desktop or tej-stack shows at least one FAIL, otherwise
   remove it in a release.
4. Undo cost: low. Ten Markdown files plus this spec and the release files; the ledger already
   takes any check id.
5. Outcome counters: ledger column `12=<PASS|FAIL|NA|UNVERIFIED>` per verdict.

## 0. The story and the class it belongs to
What bugs me is that "the tests passed" can mean nothing ran. Right now the evaluator reads the
run log the session saved and greps it for failures, so a log that says `collected 0 items` and
`exit=0` reads as green, and a new test that would pass on the old code too reads as coverage.
What I want to do is give the evaluator one more core check that asks for proof the checks did
real work: something ran, the outputs were not empty, and every new check was seen failing on
the code before the fix. It should work because the session already writes run logs to
`runs/`; it only needs to save one more run, against the unfixed code, and the evaluator only
needs to read it.

| Shape | Example | Wanted | Fires? |
|---|---|---|---|
| Suite collected or ran zero tests | `collected 0 items`, `Ran 0 tests`, `0 passing`, every test skipped | FAIL with the log line | yes |
| New assertion that passes on empty output | `assert a == b` where both can be `[]` | FAIL unless it also asserts non-empty or the expected length | yes |
| New test or check with no run on the unfixed code | test added, only a green run recorded | FAIL: record a run showing it fails without the change | yes |
| Weakened check | new `skip`, `xfail`, relaxed tolerance, smaller input, fewer cases | FAIL unless the spec names it and the user approved | yes |
| Tested something other than what ships | a mock of the path under test, a non-production flag or config | FAIL unless the spec says why the real path cannot run | yes |
| Docs-only or harness-text change with no runnable check | edit to a SKILL.md | NA | MUST NOT |
| Test freeze in `working-style.md` | bugfix reproduced by inspection | reads the reproduction script's before and after output instead of a new test | MUST NOT fail for the missing test |
| Repair of an existing test | fixing a broken fixture path | no "fails on unfixed code" run required | MUST NOT |
| Skips the baseline in `project-workflow.md` already lists | known flaky test skipped on Windows | PASS | MUST NOT |

## 1. ASCII block diagram
```
feature 10-11 / bugfix 4-6 --*records "unfixed" run--> .context/4-scratchpad/runs/<name>-unfixed.log
                    |
                    v
agents/evaluator.md checks 1..11, *12 checks did real work* --> VERDICT + LEDGER: ... 12=<R> ...
                    |
                    v
compound 2b *counts core ids 1..12* (report only)
```

## 2. End-to-end data flow
1. `skills/feature/SKILL.md` step 10 and `skills/bugfix/SKILL.md` step 4: each test or check the
   diff adds gets one run against the code without the change, saved as a run log.
2. `agents/evaluator.md` check 12 reads the run logs and the diff: zero-ran runs, empty-output
   assertions, unproven new checks, weakened checks, mocked paths.
3. The LEDGER line carries `12=<R>`; extra checks shift their display numbers to 13, 14, ... (ids
   are slugs, so the ledger is unaffected).
4. `skills/compound/SKILL.md` 2b reports core ids `1`..`12` as counts only.
5. `.claude/rules/project-workflow.md` and the init template
   `plugins/tej-core/templates/rules/project-workflow.md`: the Suites heading names checks 9 and
   12, because check 12 reads that table's baselines to tell a known skip from a run that did
   nothing. The template ships to every repo init sets up.
6. `ARCH-tej-core-skills.md` records check 12 and its kill date; `evals/tej-core/feature.md` and
   `bugfix.md` carry one case per taxonomy row; `IN-FLIGHT-AUDIT.md` lists the branch.

## 3. Latency and storage budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| Evaluator run | n/a (agent time) | unmeasured | run logs, diff | none | none |
| Session | one extra suite run per new check | unmeasured | none | one log per unfixed run | none |
No hook or script changes, so no per-tool-call cost.

## 4. Resilience matrix
| Call | Profile | Timeout / first-byte deadline | Retries | Fallback chain | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| evaluator agent | Resilient | `.evaluator-running` minutes | loop until PASSED | user shown why a rule does not apply | user stop | REJECTED with file:line and the log line |

## 5. Non-obvious edge cases
1. A repo whose only suite is slow or user-run: the evaluator never runs it, so check 12 reads the
   recorded logs or marks UNVERIFIED, same as check 9. No new runs by the evaluator.
2. A new check that cannot run on the unfixed code because the code it calls does not exist yet
   (a new function): an import or name error on the unfixed run counts as failing, and the
   evaluator says so rather than demanding a behavioral failure.
3. Display numbering: extra checks used to show as 12, 13, ...; they now start at 13. Ledger ids
   are slugs, so old ledger rows still parse and count.

## 6. Cross-repo impact
- Contracts touched: the evaluator's LEDGER line gains id `12`. Older ledger rows simply lack it.
- Deploy order: a normal release; installed copies pick it up with `claude plugin update`.
- What an older installed client does: keeps 11 core checks until updated.

## 7. UI (if any)
None.

## 8. Verification plan
- `python scripts/validate.py` (the repo suite).
- Skill behavior is observed in a real Claude Code session with the plugin installed, which is
  user-run per `project-workflow.md`: unverified here.
- Test policy: normal; no new test files needed for Markdown.

## 9. Acceptance criteria
- [x] `agents/evaluator.md` has core check 12 with every "yes" row above, and the NA and MUST NOT rows.
- [x] `feature` and `bugfix` tell the session to record the unfixed run the check reads.
- [x] Ledger id range and display numbering updated in evaluator, compound, ARCH doc.
- [x] Eval cases added for every taxonomy row, firing and must-not-fire.
- [x] Release 0.16.0: VERSION, CHANGELOG, five manifests; `validate.py` passes.
- [ ] Core case observed on the real surface (a real session REJECTing a zero-test run).
- [x] `tej-core:evaluator` PASSED (round 3, 2026-12-15).
