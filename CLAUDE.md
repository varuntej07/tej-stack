# Tej Stack (router)

Tej Stack is a marketplace of three Claude Code and Codex plugins for solo founders: `tej-stack`
(evidence-first audit skills), `tej-core` (the harness: rules, hooks, spec-first feature and
bugfix loops, evaluator gate) and `speed-dial` (a prompt hook that runs saved commands). Every
description leads with this: skills show proof or say nothing. All Markdown, bash, Python and one
Node script; MIT; no telemetry leaves the machine. This file only routes; detail lives in
`.claude/rules/` and `.context/1-docs/`.

## Canonical paths

| Repo | Path | Remote |
|---|---|---|
| tej-stack | `C:/Users/varun/mobileapps/tej-stack` | `varuntej07/tej-stack` |

Never read, edit or cite: nothing excluded.

## STOP: Before planning or editing any file, read its ARCH doc

All under `.context/1-docs/`. Subsystem lookup:

| Paths | Read first |
|---|---|
| `plugins/tej-stack/` (skills, `bin/check-update.sh`), `evals/*.md`, `docs/skills.md` | `ARCH-skills-pack.md` |
| `plugins/tej-core/hooks/`, `plugins/tej-core/scripts/`, `plugins/tej-core/rules/` | `ARCH-tej-core-hooks.md` |
| `plugins/tej-core/skills/`, `plugins/tej-core/agents/`, `plugins/tej-core/templates/`, `evals/tej-core/` | `ARCH-tej-core-skills.md` |
| `VERSION`, `CHANGELOG.md`, `*/plugin.json`, `.claude-plugin/`, `.agents/`, `scripts/`, `.github/` | `ARCH-packaging.md` |
| `plugins/speed-dial/`, `docs/speed-dial.md` | `ARCH-speed-dial.md` |

Always-on rules: `.claude/rules/` (`architecture-invariants.md` holds the hard constraints;
`project-workflow.md` holds this repo's suites, evals, evidence sources and release steps).
Contributor rules: `AGENTS.md` and `CONTRIBUTING.md`.

## Core micro-invariants

- **Done means the symptom is observed gone** on the real surface; otherwise say "unverified".
- **Trace the path, never trust a comment.** Empty results and healthy must never look identical.
- **Failures keep their cause.** Every error the user sees says why.
- **A hook never breaks a session.** Every hook script exits 0 on its own failure and stays well
  inside its timeout; a cancelled SessionStart hook loses all of its output
  (`plugins/tej-core/scripts/orient.sh:6-10`).
- **Every change that ships is a release.** `VERSION`, the newest `CHANGELOG.md` entry and all
  five manifests agree (`scripts/validate.py:46-65`).

## Working style

- Explanations are a short first-person cofounder story (pain, how it works now, the idea, why it
  works). Chat says what changed, what is wrong and what the user does next. Never the em dash.
- The spec, not the chat, carries: ASCII block diagrams, data flow, latency and storage read/write
  budgets, 2-3 non-obvious traced edge cases, the FastFail or Resilient matrix.
- The user commits and pushes main; never without their word in the current message. Commands
  handed to the user are PowerShell.

## tej-core skills

| Skill | Does |
|---|---|
| `/tej-core:feature` | ARCH read, `SPEC-<slug>.md`, approval stop, build, evaluator loop, compound |
| `/tej-core:bugfix` | Taxonomy incl. must-not-fire cases, explain first, root-cause fix, evaluator, compound |
| `/tej-core:search` | Read-only call graph + latency/resilience audit to `.context/4-scratchpad/` |
| `/tej-core:pr` | Evaluator + duplication review, commit hygiene, PR draft to scratchpad |
| `/tej-core:release` | Multi-repo preflight scorecard; asks before any build, tag, push or deploy |
| `/tej-core:compound` | Updates ARCH docs, rules, in-flight audit, archives specs |
