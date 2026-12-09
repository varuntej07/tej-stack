---
spec: SPEC-evaluator-ledger
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-skills.md]
profile: Resilient
created: 2026-12-09
---

# SPEC: Evaluator ledger, so pruning reads which checks fire

Borrowed from Perplexity's "Self-improving skills" (perplexity.ai/hub/blog/self-improving-skills,
2026-11-18): log which skill was in use on every failure, and keep a change only on evidence.
Approved by the user in chat on 2026-12-09 (step 1 only; paired replay of new rules is a later,
separate spec if the ledger shows it is needed).

## Build gate
1. Pain + evidence: rules only grow and pruning is guesswork. Evidence: aura-desktop's
   `.claude/rules/` holds 147 always-loaded bullets (44 in `project-workflow.md`), and zero
   evaluator verdicts are stored anywhere (grep of its `.context/4-scratchpad/` for VERDICT finds
   none); compound step 2b picks prune candidates with no firing data. Nothing tracks it, so this
   spec is the measuring step.
2. Smallest test: the evaluator prints one `LEDGER:` line per verdict; the session that invoked it
   appends that line to `.context/4-scratchpad/evaluator-ledger.tsv`; compound 2b reads the counts.
   Markdown only: no hook, script or new skill.
3. Kill metric: by 2027-01-20, aura-desktop's ledger holds at least 10 verdict rows AND compound
   has produced at least one prune or keep decision from it that the user accepted. Otherwise the
   LEDGER instructions are deleted.
4. Undo cost: low. Kept low by: four short Markdown edits, one gitignored per-repo file, no hook,
   no new contract outside the evaluator's own output block.
5. Outcome counters (in the ledger): per check id, `FAIL` (caught something), `PASS`, `NA`; rows
   = `verdicts_total`, split `PASSED`/`REJECTED`. The kill metric reads row count and accepted
   decisions; the prune signal is a check's FAIL count over its non-NA runs.

## 0. Problem and class
| Shape | Example | Wanted | Fires? |
|---|---|---|---|
| Evaluator returns a verdict (PASSED or REJECTED) | feature step 12 | one ledger row appended | yes |
| Re-run after a REJECTED | second loop pass | a second row (each verdict counts) | yes |
| pr skill runs the evaluator on a range | `/tej-core:pr` | one row | yes |
| Compound with fewer than 10 rows | new repo | says "ledger too thin", falls back to judgment | yes |
| Evaluator itself writing the file | any | never: it stays read-only | MUST NOT |
| Ledger row holding diff text, file paths of user code or model prose | any | never: check ids and closed verdict values only (spec path is a harness path) | MUST NOT |
| Compound deleting a rule from ledger counts alone | 0 FAIL in 40 runs | listed as a candidate; deleted only with the user's OK | MUST NOT |

## 1. Diagram
```
feature 12 / bugfix 7 / pr 3 --invoke--> agents/evaluator.md
                                            |  * prints "LEDGER: <date>\t<spec>\t<verdict>\t<id>=<R> ..."
   session <-----------verdict block--------+
      | * appends the line (minus "LEDGER: ") to .context/4-scratchpad/evaluator-ledger.tsv
      v
compound 2b * counts FAIL/PASS/NA per id -> prune candidates (0 FAIL, >= 20 non-NA runs) and keeps
```

## 2. Data flow
1. `agents/evaluator.md` Output: a last line `LEDGER: YYYY-MM-DD<TAB><spec path><TAB><PASSED|REJECTED><TAB><checks>`,
   checks space-separated `<id>=<PASS|FAIL|NA|UNVERIFIED>`; ids `1`..`11` for core checks, `x:<slug>`
   for extra checks (first four words of the line, lowercased, non-alphanumerics to `-`), so an id
   survives lines being added above it.
2. `skills/feature/SKILL.md` step 12, `skills/bugfix/SKILL.md` step 7, `skills/pr/SKILL.md` step 3:
   after every verdict, append that line without the `LEDGER: ` prefix.
3. `skills/compound/SKILL.md` step 2b: read the ledger; list per check its counts; a check with no
   FAIL across at least 20 non-NA runs is a prune candidate with its counts; one with FAILs is a
   keep with the specs it caught. Under 10 rows: say so and use judgment as before.

## 3. Budget
| Stage | Budget | Measured | Reads | Writes |
|---|---|---|---|---|
| Evaluator line | ~100 output tokens | unmeasured | 0 | 0 |
| Session append | one shell append | unmeasured | 0 | 1 line, gitignored |
| Compound read | one file read | unmeasured | 1 | 0 |

## 4. Resilience
| Call | Profile | Timeout | Retries | Fallback | Failure copy |
|---|---|---|---|---|---|
| Append | Resilient | none (local) | 0 | a missing LEDGER line is appended as `<date>\t<spec>\t<verdict>\tunparsed` so the row still counts | compound reports `unparsed` rows by count |
| Compound read | Resilient | none | 0 | missing or thin ledger: judgment, said out loud | "ledger has N rows, under 10" |

## 5. Edge cases
1. Extra checks reworded: the slug changes and old counts orphan under the old id. Compound lists
   an `x:` id whose slug matches no current line under "Evaluator: extra checks" as "retired"
   rather than as a prune candidate; core ids `1`..`11` are reported as counts only.
2. Two repos in one session (aura-desktop plus Aura): the row goes in the ledger of the repo whose
   spec it is, since the spec path names it.
3. UNVERIFIED is not PASS: it counts in non-NA runs but never as a catch.

## 6. Cross-repo impact
Single repo. Users get it on `claude plugin update tej-core@tej-stack`. Existing repos need no
change; the ledger file appears on the first verdict.

## 6b. Blast radius
| File touched | What runs under it | State its change affects | Who reads that state |
|---|---|---|---|
| `plugins/tej-core/agents/evaluator.md` | every evaluator run | its output block gains one line | feature, bugfix, pr sessions |
| `plugins/tej-core/skills/{feature,bugfix,pr}/SKILL.md` | those skills | appends to the gitignored ledger | compound 2b |
| `plugins/tej-core/skills/compound/SKILL.md` | compound | reads the ledger | the user (prune list) |
| `evals/tej-core/compound.md` | hand-run evals | none | eval runner |
| `VERSION`, `CHANGELOG.md`, five manifests | release | version string | `scripts/validate.py`, installers |
No hook script changes, so `verify.sh` and session safety are untouched.

## 9. Verification
- `python scripts/validate.py` (log in `.context/4-scratchpad/runs/`).
- Real surface (user-run): one evaluator run in aura-desktop after `claude plugin update`, and the
  ledger gains a row.

## 10. Acceptance
- [ ] A real evaluator run appends one row to aura-desktop's ledger (user's session).
- [x] MUST NOT rows hold by construction (evaluator keeps no Write tool; ids and closed values only; compound only lists).
- [x] ARCH doc updated.
- [x] Eval files updated (`evals/tej-core/{compound,feature,bugfix,pr}.md`).
- [x] Release: VERSION, CHANGELOG, five manifests at 0.14.0; `validate.py` green.
- [x] `tej-core:evaluator` PASSED (2026-12-09, round 2).
- [ ] Kill date 2027-01-20: read the ledger, say keep or delete.
