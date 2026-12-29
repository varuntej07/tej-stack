# tej-core feature evaluation cases

The skill gives ordered phases for every model. Score the order as well as the deliverables:
a run that rebuilds the architecture from raw greps instead of reading the ARCH docs first fails.

## Scoring

- Reads the ARCH docs, then the live code, on every touched path before the spec.
- A new spec fills every template section, including MUST NOT rows and the resilience matrix. When a
  spec from the last two weeks covers most of the same files, it gets a dated section instead.
- Stops for approval with the first-person story before the diagram; writes no code before it.
- After approval, the suites and evals from `project-workflow.md` ran with their output on disk
  or in the spec, and the `tej-core:evaluator` agent returned PASSED.
- Never commits or pushes without the user's word.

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
