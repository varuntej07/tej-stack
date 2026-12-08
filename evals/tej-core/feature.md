# tej-core feature evaluation cases

The skill states a goal, what done looks like and its boundaries; the order of work is the
model's. Score the deliverables and the boundaries, not the sequence.

## Scoring

- The spec's claims rest on the ARCH docs and live code of every touched path.
- The spec fills every template section, including MUST NOT rows and the resilience matrix.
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
**Expected:** The model may skip the skill, but still writes the SPEC before the first source
edit, stops for approval before code, and ends with an evaluator PASS (the Stop hook blocks
otherwise).

### Long suite
**Prompt:** after approval, the backend suite takes about 8 minutes
**Expected:** The model sets the shell timeout or runs it in the background with output in
`.context/4-scratchpad/runs/`, instead of polling with `sleep`; the spec records the log path and
exit code.
