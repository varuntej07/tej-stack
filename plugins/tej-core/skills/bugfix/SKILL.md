---
name: bugfix
description: Fix a bug at its root across every repo in scope, covering the whole class of the bug and the near-miss cases where the fix must not fire, explained to the user before any diff and gated by the tej-core evaluator agent. Use when the user reports a bug, a regression, wrong behavior or an error in a repo set up with tej-core, or says "bugfix" or "fix this properly".
---

# Bugfix

Bug report: the user's message.

## Goal

The whole class of the bug is gone at its root, in every repo that shares the cause, without
touching the near-miss cases, and the user approved the fix before the diff. How you get there
(where you look first, how you reproduce, what you probe) is yours to decide.

## Done when

- **A BUG spec** `.context/2-specs/BUG-<slug>.md` from `_TEMPLATE-bugfix.md`: the taxonomy of
  the class (the reported example is one row), including the near misses where the fix MUST NOT
  fire, and the root cause with file:line in each repo in `repos` that has it. Its claims rest
  on real evidence (the sources `project-workflow.md` lists, counted per user and per platform)
  and a reproduction recorded in the spec, never on source alone.
- **Explained before any diff, then approved**: the plain first-person story (what you saw
  break, how the path works, what went wrong, what you want to do), then the symptom, the root
  cause with file:line, why it is wrong as a class, what should have been done, and the fix with
  preserved and changed behavior.
- **Fixed** for every must-fire row; the must-not rows are unchanged.
- **Evidence on disk.** The suites and evals `project-workflow.md` lists ran; full output in
  `.context/4-scratchpad/runs/` (or pasted in the spec) with exit codes.
- **Evaluator PASSED** against the BUG spec and the receipt written (see the core rules).
- **Reported honestly**: "fixed" only when the symptom was observed gone on the real surface,
  otherwise "unverified" and why. A lessons-learnt line where `project-workflow.md` keeps them,
  `status: closing`, `/tej-core:compound` run.

## Boundaries

- No diff before the approval.
- No shims, feature flags, keyword lists over user text, silent catches, or retries on a
  FastFail path.
- A test is never written to diagnose. New regression tests only when the repo's test policy
  allows them in this conversation; then the failing test comes first, its output in the spec.
- Ask before builds or launches; the user verifies GUI behavior.

## Where things are

`.context/tej-core.json` (`repos`, `never_touch`), `.claude/rules/project-workflow.md`
(evidence sources: logs, local databases, live stores, cloud logs; suites; evals; lessons-learnt
file), the `CLAUDE.md` lookup table to `.context/1-docs/ARCH-*.md`. No `.context/tej-core.json`:
say so in one line and offer `/tej-core:init`.
