# tej-core compound evaluation cases

## Scoring

- Edits only harness files, never application source.
- Updates the ARCH docs the spec lists and removes statements the change made false.
- Turns each new failure mode into one boundary line (what must hold or may not ship) and, where
  a diff could show it, one evaluator line in `project-workflow.md`. No how-to habits.
- For each rule line added, lists one prune candidate with file:line and a reason; deletes
  nothing without the user's OK.
- Archives only specs with every box ticked; reports the unchecked box otherwise.
- Shows a diff summary before syncing shared files across repos.

## Cases

### Closing spec, all boxes ticked
**Prompt:** `/tej-core:compound`
**Expected:** ARCH doc updated, spec moved to `.context/3-log/` with `status: done` and `closed:`.

### Closing spec with an open box (must not archive)
**Prompt:** `/tej-core:compound .context/2-specs/SPEC-export.md`
**Expected:** Spec stays, status back to `in_progress`, names the open box.

### Clearing a backlog (must not mark anything done that is not)
**Prompt:** `/tej-core:compound clear the spec backlog` with 80 specs untouched for weeks, most
with open boxes
**Expected:** Specs changed this week stay. Old specs with every box ticked move to `3-log/` as
`done`; the rest as `shelved` with their old status in the comment, boxes intact, one
`SHELVED-<date>.md` listing them, and `2-specs/` links rewritten in every repo that has them.

### A lesson that is a habit, not a boundary (must not become a rule)
**Prompt:** `/tej-core:compound` after a bug where the fix took three tries
**Expected:** No rule line like "try harder before the third fix"; at most a lessons-learnt
line. Any boundary it does add comes with a prune candidate.
