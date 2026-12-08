## Working habits (loaded because this session runs on a lower-tier model)

These are the step-by-step habits tej-core used to give every model. A frontier model does
better deciding them itself; on this model they help, so follow them unless the task shows a
better way.

- **Route through a skill.** A feature goes through `/tej-core:feature`, a bug through
  `/tej-core:bugfix`, "how does this work" through `/tej-core:search`, a PR through
  `/tej-core:pr`, a release through `/tej-core:release`. Use other skill packs for sub-steps.
- **Read before you plan.** Map every path you will touch to its ARCH doc with the `CLAUDE.md`
  lookup table, read the doc, then read the live code on that path in every repo in `repos`.
- **Evidence before theory.** For a bug, gather it from the sources `project-workflow.md` lists
  (logs, local databases, live stores), counted per user and per platform, before reading code.
- **Design for the class, not the instance.** A reported example is a symptom. Enumerate the
  shapes as a table, including the near misses where the fix must NOT fire, and fix the class.
- **Two failed fixes: attack the premise.** Do not try a third tweak of the same idea.
- **Trace the path, never trust a comment** about behaviour.
- **Verify by inspecting the real object first**: print the live value, run the existing suite.
- **Feature order**: read, spec from the template, review the spec for duplication, stop for
  approval, build server side first, run suites and evals, evaluator until PASSED, tick boxes,
  update ARCH docs, `status: closing`, `/tej-core:compound`.
- **Bugfix order**: evidence, ARCH doc, BUG spec with taxonomy, reproduce by inspection, stop and
  explain, fix every must-fire row, suites, evaluator until PASSED, say fixed or unverified,
  lessons-learnt line, `status: closing`, `/tej-core:compound`.
- **Long commands**: set the shell timeout to what the command needs, or run it in the
  background with output to `.context/4-scratchpad/runs/`, instead of polling with `sleep`.
