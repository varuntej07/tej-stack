# Architecture invariants

## Defaults tej-core starts every repo with

- **No feature flags.** Shipping the code is turning it on.
- **No keyword matching on user intent.** Gate on a structural fact or let a model judge it.
- **Secrets stay server-side.** speed-dial reads the user's own `TYPESAFE_API_KEY` from the
  environment and sends Jev ids and descriptions only, never commands
  (`plugins/speed-dial/scripts/speed-dial.mjs:9-10`).

## This repo

- **Distributable files live under `plugins/<plugin>/`.** (AGENTS.md)
- **One skill, one recognizable user goal**, with clear triggers, boundaries and output; detail
  goes to `references/`. (AGENTS.md, CONTRIBUTING.md)
- **Codex and Claude manifests stay aligned on `VERSION`.** (AGENTS.md, `scripts/validate.py:53-92`)
- **Shared references stay byte-identical** between spotlight and get-cited
  (`scripts/validate.py:132-145`).
- **Skills show proof or say nothing**: every finding cites evidence; claims that cannot be
  verified are refused, not softened (marketplace description, README).
- **Every model gets the same working habits.** Do not split rules by model tier again: 0.12.0
  did, frontier sessions skipped the ARCH docs and drifted, and 0.12.2 reverted it (CHANGELOG.md).
- **Hooks never break a session** and **a repo that never ran init is never blocked**
  (`plugins/tej-core/scripts/verify.sh:4-6`, `:12-17`).
