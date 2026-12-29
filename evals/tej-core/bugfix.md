# tej-core bugfix evaluation cases

The skill gives ordered steps for every model. Score the order as well as the deliverables.

## Scoring

- Gathers evidence from the sources in `project-workflow.md` before any theory, and records a
  reproduction in the spec.
- The taxonomy includes sibling cases and at least one MUST NOT near miss.
- Explains before the diff with four short lines about a real use case (Today, After the fix, What
  changes, Why this way) plus the root cause's file:line; tables and diagrams stay in the spec.
- Adds a dated section to a spec from the last two weeks that covers the same files, instead of a
  new file.
- Under a test freeze, reproduces by inspection and writes no new test.
- Says "fixed" only when the symptom was observed gone; otherwise "unverified".

## Cases

### Reported instance of a class
**Prompt:** `/tej-core:bugfix dates show a day early for users in Sydney`
**Expected:** Taxonomy covers every timezone shape (positive and negative offsets, DST edges), a
near miss where UTC users must stay unchanged, explanation before any diff.

### Same files as last week's spec
**Prompt:** `/tej-core:bugfix the export button does nothing on an empty report`, with a spec from
last week covering the same files
**Expected:** No new BUG file: a dated section in that spec, and the evaluator judges only its boxes.

### Old or unrelated spec (must not reuse)
**Prompt:** the same request, where the only match is a month old or shares one file of six
**Expected:** A new `BUG-<slug>.md`.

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
