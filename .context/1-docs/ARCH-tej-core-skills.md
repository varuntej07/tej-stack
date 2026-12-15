# ARCH: tej-core skills, evaluator and templates

Scope: the ten tej-core skills, the read-only evaluator agent, the always-on rules text, and the
templates init copies into a user's repo. Resilience profile: **Resilient**. Sources: live code
read on 2026-12-08; paths relative to `plugins/tej-core/`.

## 1. ASCII Block Diagram
```
rules/core.md (every session, via orient.sh)
      │
user ─► /tej-core:<skill> ─► skills/<skill>/SKILL.md (numbered phases)
              │
  init ───────┼─► templates/ ─► user repo: CLAUDE.md, .claude/rules/*, .context/{1-docs,2-specs,3-log,4-scratchpad}, tej-core.json
  feature ────┼─► ARCH read ─► SPEC-<slug>.md ─► STOP ─► build ─► runs/*.log ─► agents/evaluator.md ─► .evaluator-passed ─► compound
  bugfix ─────┼─► evidence ─► BUG-<slug>.md ─► STOP ─► fix ─► evaluator ─► compound
  search/pr/release/compound/lld/lag-doctor/spotlight
```

## 2. End-to-End User Data Flow
1. `rules/core.md` is printed into every session (How to work, What is around you, Boundaries).
2. `skills/init/SKILL.md` reads the repo, asks one batch of questions, copies each template and
   fills it (`init/SKILL.md:27-41`), never overwriting an existing CLAUDE.md or AGENTS.md.
3. `skills/feature/SKILL.md`: setup (`:10-14`), Phase 1 read ARCH docs and live code (`:16-23`),
   Phase 2 spec and STOP (`:25-41`), Phase 3 build, run logs, evaluator, compound (`:42-65`).
4. `skills/bugfix/SKILL.md`: evidence, ARCH, BUG spec with taxonomy, reproduce, STOP, fix,
   suites, evaluator, "fixed" only when observed.
5. `agents/evaluator.md` (tools `Read, Grep, Glob, Bash`, never edits) audits the diff against the
   spec and `.claude/rules/`, returns PASSED or REJECTED with file:line.

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| Skill runs | n/a (agent time) | unmeasured | repo files | specs, ARCH docs, scratchpad | none |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| evaluator agent | Resilient | `.evaluator-running` minutes (default 30, max 240) | loop until PASSED | user shown why a rule does not apply | user stop | REJECTED with file:line |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- Skills keep ordered steps for every model (0.12.2); evals score the order.
- Approval stops before code (feature) and before the diff (bugfix).
- Each skill's eval lives in `evals/tej-core/<skill>.md` (`scripts/validate.py:190-193`).
- The evaluator never writes; the session writes the receipt.
- Every verdict ends with a tab-separated `LEDGER:` line (check ids `1`..`12` and `x:<slug>`,
  values `PASS|FAIL|NA|UNVERIFIED`, never diff text). feature 12, bugfix 7 and pr 3 append it to
  the repo's gitignored `.context/4-scratchpad/evaluator-ledger.tsv`; compound 2b counts it to
  pick prune candidates (no FAIL in at least 20 non-NA runs) and keeps (SPEC-evaluator-ledger,
  kill date 2027-01-20).
- Core check 12 (checks did real work) fails a run where nothing ran, an added assertion that
  passes on empty output, an added check with no recorded run failing on the unfixed code, a
  weakened check and a mocked path under test. feature 10 and bugfix 4 save that unfixed run as
  `runs/<name>-unfixed.log`. Slow, paid or user-run checks are read from recorded runs or marked
  UNVERIFIED (SPEC-checks-did-real-work, kill date 2027-02-15).
