# Project workflow (read by every tej-core skill and the evaluator)

## Evidence sources (bugfix step 1)
- Hook outcomes on this machine: `~/.claude/tej-core/counters.tsv` (date, session, kind, outcome,
  detail; closed values only). Count with
  `awk -F'\t' '{print $3, $4, $5}' ~/.claude/tej-core/counters.tsv | sort | uniq -c`.
- Per-session hook state: `~/.claude/tej-core/state/<session>/` (meter totals, 7-day retention).
- Session transcripts: `~/.claude/projects/<slug>/*.jsonl` (what a skill actually did in a run).
- Hook smoke runs: pipe a JSON hook input into the script, for example
  `echo '{"session_id":"smoke","source":"startup"}' | bash plugins/tej-core/scripts/orient.sh`.
- CI: `gh run list --workflow validate.yml` for the Ubuntu and Windows runs.

## Suites (feature step 11, bugfix step 6, evaluator check 9)
| Area | Fast command the evaluator may run | Baseline (known failures) |
|---|---|---|
| Whole repo: manifests, versions, skills, links, evals, shared references | `python scripts/validate.py` | none |
| Bash hook syntax | `bash -n plugins/tej-core/scripts/<file>.sh` | none |
| Stop gate ownership (`verify.sh`, `outward.sh`, `track.sh`, `claim.awk`, `config.sh`) | `python scripts/test_verify_gate.py` (about 2 minutes) | none |
| Python hook syntax | `python -m py_compile plugins/tej-core/scripts/meter.py` (delete `__pycache__` after) | none |
| Installers | `./scripts/install.sh both --user --home "$TMPDIR/ts-home"` and `.\scripts\install.ps1 both -Scope user -HomeDirectory "$env:TEMP\ts-home"` | none |

Slow, paid or user-run commands (the evaluator never runs these; it asks for recorded output):
a real Claude Code session with the changed plugin installed (`claude plugin update`), which is
how skill behavior is observed.

## Evals
| Subsystem | Eval command | Paid? |
|---|---|---|
| tej-stack skills | Prompts in `evals/<skill>.md`, run by hand in a real session | Model time |
| tej-core skills | Prompts in `evals/tej-core/<skill>.md`, run by hand in a real session | Model time |

Every skill behavior change updates its eval file (AGENTS.md). Every new skill needs direct,
indirect, negative and boundary cases (CONTRIBUTING.md step 3).

## Contract doc and in-flight audit
Contract doc for cross-repo shapes: none (single repo). The cross-file contracts are the hook
input JSON (Claude Code hooks reference), `.context/tej-core.json` (`plugins/tej-core/scripts/config.sh:3-10`)
and the `TEJ_STACK:` update line (`plugins/tej-stack/bin/check-update.sh:4-7`). In-flight audit:
`.context/2-specs/IN-FLIGHT-AUDIT.md`. Lessons-learnt file: `CHANGELOG.md` entries carry the why.

## UI rules (feature step 6)
No app UI. HTML outputs (`lld` template, walkie-talkie and promo-reel assets) are checked by
opening the generated page. No mockup required.

## Release (release skill)
A release is: bump `VERSION`, add a `## x.y.z (YYYY-MM-DD)` entry at the top of `CHANGELOG.md`,
set the same version in all five manifests (`plugins/{tej-stack,tej-core}/.{claude,codex}-plugin/plugin.json`,
`plugins/speed-dial/.claude-plugin/plugin.json`), run `python scripts/validate.py`, then the user
commits and pushes `main`. Users pick it up with
`claude plugin marketplace update tej-stack; claude plugin update <plugin>@tej-stack`. Commit
message: `Release x.y.z: <shipped outcome>`.

## Sync (compound step 5)
Shared files kept byte-identical: the five references listed in `scripts/validate.py:132-135`
(spotlight and get-cited). Everything else is per-plugin.

## Evaluator: extra checks
- A new or renamed skill has `agents/openai.yaml`, an eval file, a row in `docs/skills.md` and,
  for tej-stack skills, a row in the `tej` router table (`plugins/tej-stack/skills/tej/SKILL.md:12-26`).
- `SKILL.md` stays concise; detailed material lives in `references/` (AGENTS.md, CONTRIBUTING.md).
- A hook script change keeps exit 0 on its own failure and adds no process per tool call
  without saying the cost (`plugins/tej-core/scripts/outward.sh:19-22`).
- No em dash in any shipped file the user reads.
