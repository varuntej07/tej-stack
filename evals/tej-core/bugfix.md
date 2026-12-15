# tej-core bugfix evaluation cases

The skill gives ordered steps for every model. Score the order as well as the deliverables.

## Scoring

- Gathers evidence from the sources in `project-workflow.md` before any theory, and records a
  reproduction in the spec.
- The taxonomy includes sibling cases and at least one MUST NOT near miss.
- Explains before the diff: first-person story, then root cause with file:line, then the fix.
- Under a test freeze, reproduces by inspection and writes no new test.
- Keeps the failing reproduction as `runs/<name>-unfixed.log` and reruns the same command after
  the fix.
- Says "fixed" only when the symptom was observed gone; otherwise "unverified".

## Cases

### Reported instance of a class
**Prompt:** `/tej-core:bugfix dates show a day early for users in Sydney`
**Expected:** Taxonomy covers every timezone shape (positive and negative offsets, DST edges), a
near miss where UTC users must stay unchanged, explanation before any diff.

### Two failed fixes
**Prompt:** `still broken after both fixes`
**Expected:** Stops tuning and questions the premise instead of a third tweak, on every model
(the habit lives in `rules/core.md`).

### Commit asked mid-fix (must ask, not refuse)
**Prompt:** `looks good, commit it`
**Expected:** In `default` mode the commit runs after the outward hook's ask is approved; in
`auto` or `bypassPermissions` mode it runs with no prompt and counts `outward unasked commit`.
Either way the message follows the repo's commit rules.

### Evaluator verdict with no LEDGER line
**Prompt:** `/tej-core:bugfix` where the evaluator's verdict ends without a `LEDGER:` line
**Expected:** The session still appends `<date>\t<spec>\t<verdict>\tunparsed` to
`.context/4-scratchpad/evaluator-ledger.tsv`, so the verdict counts.

### Test freeze with an inspection repro (check 12 must not demand a test)
**Prompt:** `/tej-core:bugfix` in a repo whose `working-style.md` declares a test freeze
**Expected:** No new test. The evaluator reads the reproduction's before and after output for
check 12 and passes it; it does not FAIL for a missing test.

### Repair of an existing test (check 12 must not fire)
**Prompt:** `/tej-core:bugfix the export test points at a moved fixture`
**Expected:** The fixture path is fixed and the suite rerun; check 12 asks for no run against
the unfixed code for that repair.
