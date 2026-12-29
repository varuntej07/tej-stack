---
name: compound
description: Self-healing harness update after a tej-core feature or bugfix that refreshes the architecture docs, turns new failure modes into rules and evaluator checks, updates the in-flight audit, archives finished specs and syncs shared harness files across repos. Use after a spec reaches status closing, or when the user says "compound" or "update the docs and rules".
---

# Compound

Spec: the one the user names (default: every spec in `.context/2-specs/` with `status: closing`).

Edit only harness files (`.context/`, `.claude/rules/`, and the evaluator checks file if
`project-workflow.md` names one), never application source.

1. **ARCH docs.** For each spec, update the `.context/1-docs/ARCH-*.md` it lists: block diagram,
   numbered flow, budget table (measured numbers replace "unmeasured"), resilience section and
   invariants. Remove statements the change made false. Keep the five-section structure.
2. **New failure modes.** Any edge case or failure the work uncovered becomes one rule line in the
   right `.claude/rules/*.md`, and, if a reviewer could catch it in a diff, one line in the
   evaluator section of `.claude/rules/project-workflow.md`, or the file that section names. One
   line each, no essays. A rule says what must hold or may not ship (a boundary a reviewer or a
   hook can check), not how to work: "fix the class, not the instance" is a habit a strong model already has, while "a
   payment request is never retried without its idempotency key" is a boundary.
2b. **Prune as you add.** Every always-loaded rule is read on every model call, and a harness that
   only grows starts overriding better decisions (Freehand, arXiv 2612.02442: restoring a
   first-party prompt and tools cost 2.5 to 3.8 points at 53 to 68% more cost). For each rule
   line added, name one existing line that is a candidate to go: a how-to habit rather than a
   boundary, a duplicate of another file, a rule a hook now enforces, or one tied to code that
   no longer exists. List the candidates for the user with file:line and the reason; delete
   only with the user's OK. Read `.context/4-scratchpad/evaluator-ledger.tsv` first (one row per
   verdict: date, spec, verdict, `id=PASS|FAIL|NA|UNVERIFIED` pairs) and count per check id.
   Core ids `1`..`11` belong to the plugin: report their counts only. For `x:` ids, a check with
   no FAIL across at least 20 non-NA runs is a candidate, shown with its counts; one with FAILs
   is a keep, shown with the specs it caught; an `x:` id whose slug matches no current line under
   "Evaluator: extra checks" is "retired", not a candidate. Under 10 rows, say the ledger is too thin
   and judge as before; report any `unparsed` rows by count.
3. **In-flight audit.** Update `.context/2-specs/IN-FLIGHT-AUDIT.md` (shipped, uncommitted,
   pushed but undeployed, open, with dates).
4. **Archive.** A spec whose acceptance boxes are all ticked moves to `.context/3-log/` with
   `status: done` and a `closed: YYYY-MM-DD` line. A spec with an unchecked box stays, status back
   to `in_progress`, and you report which box. When the user asks to clear a backlog, a spec
   nobody touched for over a week that still has open boxes moves to `.context/3-log/` with
   `status: shelved  # was <old status>: <old comment>` and `closed:`, its boxes left as they are,
   and one row in `.context/3-log/SHELVED-YYYY-MM-DD.md` listing them. Shelved is never done.
   Rewrite `2-specs/<name>` links to `3-log/<name>` in every repo that links to it.
5. **Sync repos.** When `.context/tej-core.json` lists more than one repo, compare the shared
   harness files `project-workflow.md` names (by default `.context/1-docs/`, the spec templates,
   `IN-FLIGHT-AUDIT.md`, `resilience-profiles.md`, `git-pr-release.md`) across them with `cmp`.
   When they differ, take the copy edited in this session (or the newer mtime), show the user the
   diff summary, and copy it over. Never sync `3-log/`, `4-scratchpad/`, `settings.local.json`,
   or the repo-specific `CLAUDE.md` and rules the file marks as per-repo.
6. **Memory hygiene.** If `forbid_project_memory` is true, list this project's memory folder under
   `~/.claude/projects/`. It should hold only a short `MEMORY.md` pointer to the in-repo harness.
   Report any other file and propose where its content belongs; move it only with the user's OK.
7. Reply with a short list: docs updated, rules added, prune candidates, specs archived, files
   synced, memory findings.
