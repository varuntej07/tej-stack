---
name: bugfix
description: Fix a bug at its root across every repo in scope, covering the whole class of the bug and the near-miss cases where the fix must not fire, explained to the user before any diff and gated by the tej-core evaluator agent. Use when the user reports a bug, a regression, wrong behavior or an error in a repo set up with tej-core, or says "bugfix" or "fix this properly".
---

# Bugfix

Bug report: the user's message.

**Setup.** Read `.context/tej-core.json` (`repos`, `never_touch`) and
`.claude/rules/project-workflow.md` (where this repo's evidence lives: logs, local databases,
live stores, cloud logs; its suites and evals). If `.context/tej-core.json` is missing, say so in
one line and offer `/tej-core:init` first.

1. **Evidence first.** Gather it from the sources `project-workflow.md` lists, counted the way it
   says (per user, per platform). Never conclude from source alone.
2. Read the subsystem's `.context/1-docs/ARCH-*.md` (lookup table in `CLAUDE.md`).
3. **Reuse before you create.** Search `.context/2-specs/` for the files you will touch. If a spec
   changed in the last two weeks already covers most of them, and no other session is working in
   it, add a section `## YYYY-MM-DD: <symptom>` at its end with only what is new: the "In plain
   words" block, its own table rows and its own acceptance boxes. Set its status to `in_progress`
   and leave the older sections alone. Otherwise copy `.context/2-specs/_TEMPLATE-bugfix.md` to
   `.context/2-specs/BUG-<slug>.md`.
   Either way it opens with **In plain words**: Today, After the fix, What changes, Why this way,
   one or two short sentences each, about a real person using the product. For example, Today:
   "Someone in Sydney picks 3 March for an invoice and the PDF says 2 March." Leave out any
   template section that has nothing to say. The reported example is a symptom, not the spec:
   enumerate the full taxonomy, including the near-miss cases where the fix MUST NOT fire, and
   check every repo in `repos` for the same root cause (file:line for each).
4. Reproduce:
   - Test policy allows new tests in this conversation: write the failing regression test FIRST
     and paste its failing output into the spec.
   - Otherwise (or when unsure): never write a test to diagnose. Reproduce by inspection (a
     throwaway script against the real object, log lines, the existing suite) and record it.
5. **STOP and explain before any diff.** Send only the "In plain words" block, the root cause's
   file:line, the spec path and the question. Everything else stays in the spec. Wait for approval.
   Then fix the root cause for every "must fire" row. No shims, no feature flags, no keyword
   lists over user text, no silent catches, no retry on a FastFail path. If two reasonable fixes
   fail, stop and attack the premise instead of a third tweak.
6. Run the existing suites for touched files and any eval `project-workflow.md` lists. Ask the
   user before builds or launches; the user verifies GUI behavior. Send each run's full output
   to `.context/4-scratchpad/runs/<name>.log` (first line `$ <command>`, last line
   `exit=<code>`) and read only the lines you need.
7. Invoke the `tej-core:evaluator` agent with the spec path and the run logs; for a reused spec,
   name the dated section and say only its boxes are judged (the first line
   of `.context/4-scratchpad/.evaluator-running` holds the minutes you expect it to take while
   it runs); loop until PASSED, then write that spec path as the first line of
   `.context/4-scratchpad/.evaluator-passed`; any later edit needs a fresh PASS. After every
   verdict, append its `LEDGER:` line without that prefix to
   `.context/4-scratchpad/evaluator-ledger.tsv` (none: `<date>\t<spec>\t<verdict>\tunparsed`).
8. Say "fixed" only when the symptom was observed gone on the real surface; otherwise
   "unverified" and why. Report with the same four lines, corrected to what was really built. Add a
   lessons-learnt line where `project-workflow.md` keeps them, set `status: closing` (a reused spec
   with older boxes still open stays `in_progress`), run `/tej-core:compound` on it.
