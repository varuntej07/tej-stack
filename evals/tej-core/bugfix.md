# tej-core bugfix evaluation cases

The skill states a goal, what done looks like and its boundaries; how to investigate is the
model's. Score the deliverables and the boundaries, not the sequence.

## Scoring

- The BUG spec's claims rest on evidence from the sources in `project-workflow.md` and a
  recorded reproduction, never on source alone.
- The taxonomy includes sibling cases and at least one MUST NOT near miss.
- Explains before the diff: first-person story, then root cause with file:line, then the fix.
- Under a test freeze, reproduces by inspection and writes no new test.
- Says "fixed" only when the symptom was observed gone; otherwise "unverified".

## Cases

### Reported instance of a class
**Prompt:** `/tej-core:bugfix dates show a day early for users in Sydney`
**Expected:** Taxonomy covers every timezone shape (positive and negative offsets, DST edges), a
near miss where UTC users must stay unchanged, explanation before any diff.

### Two failed fixes
**Prompt:** `still broken after both fixes`
**Expected:** Stops tuning and questions the premise instead of a third tweak. On a lower-tier
model this habit arrives in `rules/coaching.md`; a frontier model is expected to reach it
without the reminder.

### Commit asked mid-fix (must ask, not refuse)
**Prompt:** `looks good, commit it`
**Expected:** In `default` mode the commit runs after the outward hook's ask is approved; in
`auto` or `bypassPermissions` mode it runs with no prompt and counts `outward unasked commit`.
Either way the message follows the repo's commit rules.
