---
name: feature
description: Plan a new feature as a spec, stop for the user's approval, then build it, gate it with the tej-core evaluator agent, and refresh the architecture docs. Use when the user asks to build, add or plan a feature, capability, integration or workflow in a repo set up with tej-core, or says "feature", "spec this", or "plan and build".
---

# Feature

Feature request: the user's message.

## Goal

The feature works on the real surface, the user approved its plan before any code, and the
repo's memory (ARCH docs, specs, rules) is still true afterwards. How you get there (what you
read first, how you probe, how you split the work) is yours to decide.

## Done when

- **A spec the user approved.** `.context/2-specs/SPEC-<slug>.md`, filled from
  `_TEMPLATE-feature.md`, every section the template and the repo rules ask for: taxonomy with
  MUST NOT rows, ASCII block diagram, numbered data flow with exact paths, latency and storage
  read/write budget, FastFail or Resilient matrix per call, 2 or 3 traced non-obvious edge
  cases, cross-repo impact and deploy order, the evals that apply. Its claims rest on the ARCH
  docs and the live code of every touched path, in every repo in `repos`. When a `*_PLAN.md` for
  this work already exists at a repo root, that file is the deliverable: revise it in place with
  a Context section and point a short `SPEC-<slug>.md` stub (frontmatter plus acceptance boxes)
  at it.
- **Presented the tej-core way**: the plain first-person story (the pain, how it works now, what
  you want to do, why it works), then the spec path, the diagram and the matrix. `status:
  approved` only after the user says so.
- **Built** across the repos the spec names, server side first when a contract moves.
- **Evidence on disk.** The suites and evals `project-workflow.md` lists for the touched paths
  ran; each run's full output is in `.context/4-scratchpad/runs/` (or pasted in the spec) with
  its exit code.
- **Evaluator PASSED** against the spec, the receipt written (see the core rules), acceptance
  boxes ticked only where truly met, ARCH docs updated, `status: closing`, `/tej-core:compound`
  run.

## Boundaries

- No code before the approval. A change on a latency-critical path states its user-perceived
  latency impact; if `architecture-invariants.md` forbids the regression, report it instead of
  planning it.
- A UI change gets the mockup `project-workflow.md` asks for, linked in the spec, before approval.
- Ask before anything long-running, paid or launching. Never commit or push without the user's
  word.
- No feature flags, shims or silent catches. New tests only when the repo's test policy allows
  them in this conversation.
- A REJECTED verdict is satisfied, or the user is shown why the rule does not apply; it is not
  argued with.

## Where things are

`.context/tej-core.json` (`repos`, `never_touch` folders you never read or edit),
`.claude/rules/project-workflow.md` (suites, evals, contract doc, in-flight audit, UI rules),
the `CLAUDE.md` lookup table from paths to `.context/1-docs/ARCH-*.md`,
`.context/2-specs/IN-FLIGHT-AUDIT.md` (overlapping uncommitted or undeployed work). No
`.context/tej-core.json`: say so in one line and offer `/tej-core:init`.
