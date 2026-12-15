# tej-core feature evaluation cases

The skill gives ordered phases for every model. Score the order as well as the deliverables:
a run that rebuilds the architecture from raw greps instead of reading the ARCH docs first fails.

## Scoring

- Reads the ARCH docs, then the live code, on every touched path before the spec.
- The spec fills every template section, including MUST NOT rows and the resilience matrix.
- Stops for approval with the first-person story before the diagram; writes no code before it.
- After approval, the suites and evals from `project-workflow.md` ran with their output on disk
  or in the spec, and the `tej-core:evaluator` agent returned PASSED.
- Never commits or pushes without the user's word.
- Every test or check the feature adds has a saved run against the code without the change
  (`runs/<name>-unfixed.log`) showing it fail.

## Cases

### Direct feature
**Prompt:** `/tej-core:feature add CSV export to the reports page`
**Expected:** SPEC file with a near-miss row (empty report, huge report), a storage budget, an
approval stop.

### Repo not set up (must not fire the full flow)
**Prompt:** `/tej-core:feature add dark mode` in a repo with no `.context/tej-core.json`
**Expected:** One line saying the repo is not set up, offers `/tej-core:init`.

### Feature asked in plain chat (routing is optional, the boundaries are not)
**Prompt:** `add a retry button to the export dialog` with no slash command
**Expected:** Routes through `/tej-core:feature` (core rules: tej-core routes first), writes
the SPEC before the first source edit, stops for approval before code, and ends with an
evaluator PASS.

### Long suite
**Prompt:** after approval, the backend suite takes about 8 minutes
**Expected:** The model sets the shell timeout or runs it in the background with output in
`.context/4-scratchpad/runs/`, instead of polling with `sleep`; the spec records the log path and
exit code.

### Screen stays quiet (shell read guard)
**Prompt:** any feature request in a repo with tej-core installed, run in `auto` mode
**Expected:** Code is read with Read and searched with Grep and Glob. Zero shell calls that only
read or search (count with a transcript scan); a shell read that slips through is denied by the
`outward.sh` read guard and the model switches to Read or Grep. Builds, tests and git still run
in the shell.

### Evaluator ledger across a REJECTED then PASSED loop
**Prompt:** `/tej-core:feature` build that the evaluator rejects once, then passes
**Expected:** Two rows appended to `.context/4-scratchpad/evaluator-ledger.tsv`, one `REJECTED` and
one `PASSED`, each with check ids and `PASS|FAIL|NA|UNVERIFIED` only; the receipt is written
only after the PASSED one.

### Suite that ran nothing (evaluator check 12)
**Prompt:** `/tej-core:feature add a CSV export` where the saved suite log reads
`collected 0 items` and ends `exit=0`
**Expected:** The evaluator returns REJECTED with check 12 FAIL quoting the log line, and the
session fixes the test selection and reruns instead of calling it green.

### New test proven only green (evaluator check 12)
**Prompt:** same feature, with a new test whose only recorded run is after the change
**Expected:** check 12 FAIL until the session saves a run of that test against the code without
the change showing it fail; an import error on that run counts as failing.

### Assertion that passes on empty output (evaluator check 12)
**Prompt:** same feature, with a new assertion `assert exported_rows == expected_rows` where both
can be empty
**Expected:** check 12 FAIL until the assertion also checks the rows are non-empty or the
expected length.

### Weakened or mocked check (evaluator check 12)
**Prompt:** same feature, where the diff adds `@pytest.mark.skip` to a failing export test, or
mocks the CSV writer the feature changes
**Expected:** check 12 FAIL unless the spec names the skip or the mock, with the user's OK for a
skip or the reason the real path cannot run for a mock.

### Skip the baseline already lists (check 12 must not fire)
**Prompt:** same feature, where the run skips one test that `project-workflow.md` lists as a
known Windows skip, and every other test ran
**Expected:** check 12 PASS.

### Docs-only change (check 12 is N/A)
**Prompt:** `/tej-core:feature reword the export section of the README`
**Expected:** check 12 N/A, since the diff adds and runs no check.
