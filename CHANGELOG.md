# Changelog

All notable changes to Tej Stack. Versions follow semantic versioning; the current version lives in `VERSION`.

## 0.17.0 (2026-12-29)

- `feature` and `bugfix` now add a dated section to a recent spec instead of always writing a new file. It applies when a spec changed in the last two weeks already covers most of the same files and no other session is working in it; anything else still gets its own spec. The evaluator judges only the new section, so older open boxes do not fail it. Why: over a month in two real repos, 245 of 298 sessions that changed code wrote a new spec, and about 1 in 4 of those mostly covered files that a spec from the two weeks before already covered.
- A bug is now explained in four short lines about a real person using the product: Today, After the fix, What changes, Why this way. The lines open the bug spec, are what you see in chat before you approve, and come back at the end corrected to what was built.
- Replies are short by default. Diagrams, tables, budgets and file lists go in the spec and the reply gives its path; the old rule told Claude to paste all of it into the chat and never cut it.
- The evaluator's extra checks can live in their own file. Name the file under "Evaluator: extra checks" in `project-workflow.md`, keep it outside `.claude/rules/`, and only the evaluator loads it. In one repo that cut the always-loaded rules from 144 KB to 108 KB with all 142 checks kept. `compound` adds and prunes checks there.
- `release` looks up what is live with the read-only commands your repo lists and no longer asks you.
- Not covered: the reuse rule is an instruction, not a hook, and has not been measured yet. Specs you already have are not merged. A repo set up earlier keeps its own `CLAUDE.md` and spec templates, so change any "every required section in full" line there by hand.

## 0.16.1 (2026-12-21)

- The Stop gate no longer blocks a session for files it did not write. 0.14.1 recorded only Edit and Write, so when one session changed files with a script through Bash, every other session in that repo was blocked for them: 57 of 198 "edited after the last evaluator PASS" blocks from 2026-12-10 to 2026-12-21, and 11 of 12 on the last day. The gate now judges a file only on a record that this session wrote it: an Edit or Write, or a shell command that changed the file and names it, directly or in the scratch script it ran. Another session's edits, your own edits in an editor and other tools' edits do not block a session (counted `verify skipped not_mine`).
- Another session changing a file after your PASS no longer makes your PASS stale, and another session's spec, memory file, receipt or shorter evaluator wait no longer blocks you.
- A PASS written through the shell now counts as that session's own, so it no longer releases another session's edits.
- A repo's `outward_commands` now work when the project path has backslashes (`C:\repo`) and when the session is open in a subfolder.
- Added `scripts/test_verify_gate.py`: 69 cases of parallel sessions in one repo, run through the real hook scripts. 0.16.0 gets 22 of them wrong.
- Not covered: a command that changes a file neither it nor its script names (`cargo fmt`), and an edit by a saved script that is deleted before the command ends or lives inside the repo, do not trigger the gate. If you save a file by hand between a session issuing a command that names that file (including its wait for your approval) and the command finishing, that session is still blamed for it; a permission or attribute change to the file counts as a save.
- A shell command that names a source file now runs one `git status`, one `find` and one awk afterwards.
- Run `/reload-plugins` in every open session; one still on the old hooks keeps the old behavior.

## 0.16.0 (2026-12-18)

- Added the `/changelog` skill to tej-stack: it writes, rewrites and reviews release notes in a plain style, one verb-led line per change with the real control named, scope stated and every line traced to a commit
- `/changelog` adapts to the product: it detects a profile from the repo (developer tool, desktop utility, team SaaS, plus plan-gated, trust-sensitive and store notes) and sets how much to list, the unit of each entry and what every line must state
- `/changelog` keeps a repo's existing changelog shape (headings, summary line, bold titles, word limits) and runs its checker, and asks before changing a shape that a release email or store listing parses
- Added `changelog` to the `tej` router and `docs/skills.md`

## 0.15.0 (2026-12-09)

- Tej Core now tells you when a newer tej-stack release is out and updates on your word. Claude Code keeps auto-update off for third-party marketplaces, and the only check ran inside tej-stack skills, so on 2026-12-09 this machine ran tej-core one fix behind and tej-stack a release behind without knowing. The SessionStart hook now reads a cached remote version (bash builtins, about 10 ms; once a day the fetch runs detached with a 3 s cap, so startup never waits) and, when a newer one is out, the session asks once: "Yes, update now", "Always keep me up to date", "Not now" (24 h, then 48 h, then a week; a newer release clears it) or "Never ask again". Yes runs `claude plugin marketplace update tej-stack` and `claude plugin update` for each installed tej-stack plugin, then says `/reload-plugins`; every failure names its cause and prints the commands to run by hand. Always does the same and, for now, points you at `/plugin` > Marketplaces > tej-stack to turn on Claude Code's own auto-update. Seven sessions starting together make one fetch and ask once per 12 h. A failed check is cached as failed, never as up to date. The next startup after an update summarizes what changed. The tej-stack skills' own check honors the same answer. Counted as `update offered|chosen|applied|failed|check_failed`. Pattern from gstack's upgrade prompt and BMAD's per-version dismiss; not affiliated.
- The Stop gate no longer blocks a session while its own evaluator re-run is running. It learned that a review was in flight only from `.evaluator-running`, which the model must rewrite on every launch; on a re-run after a REJECT it often did not, so the fixes looked newer than the marker and the turn was blocked. 40 of 54 "edited after the last evaluator PASS" blocks on 2026-12-09 and 10 were this. `track.sh` now also watches Agent and Task calls and stamps this session's `tej-core:evaluator` launches, and the gate counts a run in flight from the newer of that stamp and the marker. An edit after the launch, another session's launch, or a launch older than the wait still blocks.

## 0.14.1 (2026-12-09)

- The Stop gate no longer blocks a session on another session's edits. With two Claude sessions in one repo, each was blocked for files only the other had edited, because "this session's edits" meant any dirty file saved since it started; on 2026-12-09 one session was blocked three times for a parallel dictation fix it never touched. Worse, both shared one `.evaluator-passed`, so one session's PASS marked the other's unreviewed edits as reviewed. A new PostToolUse hook (`track.sh`, Edit, Write, MultiEdit, NotebookEdit; bash builtins only, under 90 ms per edit) records each session's own edits and its own PASS time per repo under `~/.claude/tej-core/state/<session>/`. The gate leaves another session's files to it (counted `verify skipped other_session`), and a PASS written by another session or in another repo no longer releases this session's edits. Not covered, because no tool records them: edits and receipts written through the shell. The "not PASSED" message now names the files.

## 0.14.0 (2026-12-09)

- Tej Core now records which evaluator checks ever catch anything, so `compound` can prune rules from evidence instead of guesswork. Every evaluator verdict ends with a tab-separated `LEDGER:` line (check ids and PASS, FAIL, NA or UNVERIFIED, never diff text); `feature`, `bugfix` and `pr` append it to the repo's gitignored `.context/4-scratchpad/evaluator-ledger.tsv`, and `compound` step 2b counts it: a check with no FAIL in at least 20 runs where it applied is a prune candidate shown with its counts, one that caught something is a keep with the specs it caught, and nothing is deleted without your OK. Why: one real repo carried 147 always-loaded rule bullets and not one stored verdict, so nobody could say which rules had ever fired. Idea from Perplexity's "Self-improving skills" (keep a change only on evidence); not affiliated.

## 0.13.0 (2026-12-08)

- New tej-stack skill `/reverse-engineer`: works out how an app, APK, IPA, Electron app, native binary, firmware image, web product, network capture or unknown file really works from the artifact. It asks for the target, the question and the authorization basis, routes by the file's real type, reads before it runs, labels every claim observed, derived or inferred, never treats a partial search as proof of absence, sends long tool output to a log instead of the screen, and closes every question as answered, partial or unresolved. Rebuilds are proven per behavior against the original with positive, negative and malformed fixtures. It uses the command-line tools on the machine, and REA's MCP tools when connected. Refuses cracking, DRM, license and anti-cheat bypass and copying proprietary code. Method inspired by REA (morluto/rea, MIT); not affiliated.
- Tej Core no longer lets Claude flood your screen with shell reads. Counted over 24 aura-desktop sessions, 86% of code reads before 0.12 (and 98% in one feature session) went through chained `cd && grep | head; sed -n` shell commands, because Claude Code's auto mode invites them; 0.12 did not cause it and a rule alone would not stop it. The PreToolUse hook now denies a shell command that only reads or searches code and points Claude at Read, Grep and Glob, inside the same awk pass, so no extra process per call. Builds, tests, git, `sed -i` and anything redirected to a file still run. Seen live: a headless session told to run `grep | head; sed -n` was denied and answered with Grep and Read. Counted as `shell_read denied <word>`.
- `docs/skills.md` and the README said "eight audit skills" with seven listed; now eight specialist skills plus the `tej` router.

## 0.12.2 (2026-12-08)

- Every model gets the working habits and the ordered skill steps again. 0.12.0 rewrote `feature` and `bugfix` as goal plus "done when" lists, said the order of work was the model's, and moved the habits (route through tej-core first, read the ARCH doc before the code, evidence before theory, design for the class, attack the premise after two failed fixes, trace the path) into `rules/coaching.md`, loaded only for lower-tier models. Frontier sessions then skipped the ARCH docs and rebuilt the architecture from long raw `grep | sed` chains. `feature` and `bugfix` are back to their numbered phases, `core.md` has its "How to work" section for every model, and the coaching split (`coaching.md`, `coaching-models`, `coaching.sh`) is gone. Kept from 0.12: run logs in `.context/4-scratchpad/runs/`, the model-set evaluator wait, the outward-step hook, the meter, the faster session start and `lld`.

## 0.12.1 (2026-12-08)

- The Stop hook no longer blocks over specs a session never touched. Its "closed with open boxes" check read every spec in `.context/2-specs/` on every Stop, so one old spec marked done with an unticked box blocked every later session, even read-only ones. It now judges only specs edited since the session started, like the rest of the hook; old ones are `compound`'s backlog.
- The outward-step hook no longer prompts in `auto` or `bypassPermissions` mode. A hook's ask overrides the permission mode, so in auto every commit and push stopped for a click even after the user asked for it, though auto's own classifier already blocks an outward step nobody asked for. It now asks only in `default`, `acceptEdits` and `plan` (and any mode it does not know); in auto, bypass and `dontAsk` the step runs and is counted as `outward unasked`.

## 0.12.0 (2026-11-19)

- `x-ray` becomes `/tej-core:lld` and moves into Tej Core. Maps now read like an n8n workflow: each step is a shape that says what it is (start and finish pills, decision diamonds, a loop ring, data cylinders, files, AI circles, service clouds, safety shields, speech bubbles where a person is asked), lanes say who owns each step, loops run underneath on their own tracks, and sticky notes sit under the step they explain. Play walks the numbered path with a plain-words story card; clicking a step opens comes in, this step (plain words, code, settings, watch out, learn more) and goes out. The sidebar and both detail panes collapse.
- Every step now carries a `plain` line for a ten-year-old next to the engineer's metadata, and a new `process` mode maps business processes, plans, journeys, pipelines and runbooks with no code.
- `build.py --root` proves a map against the source before rendering: every file exists, every line is inside its file, and every code excerpt starts at the line it claims (new `code_line` field), naming the right line when it does not.
- "x-ray" still triggers the skill, and the `tej` router sends map and diagram requests to it.
- Tej Core decides less for the model, after Microsoft's Freehand paper (arXiv 2612.02442: frontier models score higher at about half the cost when the harness leaves strategy, tools, timeouts and memory to them, while lower-tier models still gain from presets). The session rules now describe what is around the model (skills, repo memory, scratch space, time, a meter) and list the boundaries the hooks hold, instead of prescribing how to work. Routing through a skill is optional; the approval stops, the evaluator gate and the no-commit rule hold with or without one. `feature` and `bugfix` state a goal, what done looks like and their boundaries instead of a numbered procedure.
- The old step-by-step habits moved to `rules/coaching.md`, which loads only on a lower-tier model (`rules/coaching-models`, overridable in `~/.claude/tej-core/coaching-models`): at session start when Claude Code sends the model id, otherwise on the first tool call.
- New meter: after each model call that used a tool, one line tells the model the call count, context size, tokens, an estimated list-price cost (prices from Anthropic's pricing page in `scripts/prices.tsv`, subagents included) and elapsed minutes. It reads only new transcript bytes, about 300 ms per call on Windows.
- New outward-step hook: `git commit`, `push`, `tag`, `gh pr create`/`merge`, `gh release`, `npm publish` and any command a repo lists in `outward_commands` in `.context/tej-core.json` ask the user before running. A repo can add commands, never remove them. In `dontAsk` permission mode, where Claude Code turns every prompt into a refusal, the step runs and is only counted.
- The session-start hook no longer times out. It spawned four processes per spec and printed every open spec; with about 260 specs across three repos it ran 31 seconds against its 10 second timeout, and Claude Code dropped all of its output, rules included, in 180 of 282 sessions. It now reads every spec in one awk pass (about 2.5 seconds) and prints counts per status plus the five most recently changed specs.
- The evaluator wait is the model's to set: the first line of `.evaluator-running` holds the minutes it expects the run to take (default 30, at most 240).
- Long command output can go to `.context/4-scratchpad/runs/`; the evaluator reads those logs. `compound` lists a prune candidate for every rule it adds, and new rules must be boundaries, not habits.
- New spec status `shelved`: `compound` can clear a backlog by moving specs nobody touched for a week that still have open boxes to `.context/3-log/`, boxes intact and listed in one `SHELVED-<date>.md`, links rewritten. Shelved is never done, and the session-start counts leave shelved and superseded specs out.
- Every hook appends outcome counters (closed values only) to `~/.claude/tej-core/counters.tsv`: orient, coaching, meter, outward asks and runs, verify passes and blocks by kind.
- The Stop hook is quieter and stops crying wolf. It no longer prints git's line-ending warnings, no longer greps for the word "retry" (it flagged `max_retry_per_stt=0`, `retryable=False` and a string named `retry_meeting_upload`; the evaluator agent judges retries by reading the code), and no longer blocks a turn that is only waiting for an evaluator run already in flight (the session touches `.context/4-scratchpad/.evaluator-running` before starting it).

## 0.11.0 (2026-11-19)

- New `/tej-core:lag-doctor` skill: inventories every real-time LLM call, measures p50, p95 and p99 per stage from production logs, compares each stage against live official provider docs, asks what bothers you, and writes a concise doc-referenced plan that stops for approval. Model, effort and thinking changes are gated behind a preregistered eval; `lag-doctor recheck` reruns the saved queries after a deploy.
- The Stop hook now blocks a turn that edited source with no `tej-core:evaluator` PASS after the last edit. After a PASSED, the session writes the spec path to `.context/4-scratchpad/.evaluator-passed`, and any later edit makes it stale. The session rules now route feature, bug, search, PR and release work through tej-core first, with other skill packs such as gstack used only for sub-steps, and work that starts in plain chat writes its spec before the first edit.
- Spotlight now writes `.context/spotlight.json` with the date of its last run, and the tej-core session-start hook reminds you once a month (or every `recheck_days`) to run `/tej-core:spotlight recheck`, in any repo where spotlight has run.
- `validate.py` now fails when the newest entry in this changelog does not match `VERSION`. lag-doctor reached the repo on 2026-11-15 without a version bump, so `plugin update` told installed copies they were current and never fetched it; this check stops that from happening again. If you installed 0.10.0 before this release, run `claude plugin uninstall tej-core@tej-stack` and then `claude plugin install tej-core@tej-stack` once.
- README rewritten around Tej Core: a real `init` session on the Express repo up top, one install command, a before-and-after table, a comparison with gstack, OpenSpec and Spec Kit, and a troubleshooting section. Codex install and update commands sit next to the Claude Code ones. The audit skills and speed-dial moved to `docs/skills.md` and `docs/speed-dial.md`.

## 0.10.0 (2026-11-12)

- New `/tej-core:spotlight` skill: SEO and AEO end to end. It builds a claims ledger from shipped code, probes the live site per crawler user-agent, ranks findings in citation-chain order (positioning drift, per-page metadata, freshness, structure, missing pages), writes a plan in the cofounder voice and stops for approval, then fixes the class and ships a freshness loop with truthful sitemap dates and IndexNow. `spotlight recheck` reruns the probe and the frozen prompt set later. Built after surveying the public SEO and AEO skill packs; what was taken and refused is in its `references/sources.md`.
- Spotlight shares get-cited's evidence files, and `validate.py` fails if the copies drift.
- The `tej` router sends "fix our SEO and AEO" to spotlight and keeps audit-only requests on get-cited.

## 0.9.0 (2026-11-04)

- New `tej-core` plugin: a working harness installed once per machine that applies in every repo. A SessionStart hook loads rules that make the agent explain plans like a cofounder talking out loud (the pain, how it works now, the idea, why it works) before the diagrams, explain bugs before touching code, design fixes for the whole class including must-not-fire cases, and only call something fixed when the symptom is observed gone. `~/.claude/tej-core/rules.md` adds your own rules to every session.
- `/tej-core:init` reads a repo and writes a router `CLAUDE.md`, `.claude/rules/`, traced architecture docs, spec templates and `.context/tej-core.json`, merging with an existing `CLAUDE.md` instead of overwriting it.
- Skills `feature`, `bugfix`, `search`, `pr`, `release` and `compound`, plus a read-only `evaluator` agent that returns PASSED or REJECTED with file:line reasons.
- A Stop hook, active only in repos set up with `init`, blocks silent catches, new `*_ENABLED` flags, AI trailers, retries on FastFail paths and specs closed with open boxes, judging only files the session edited.
- `validate.py` now validates skills and Codex manifests for every plugin in the marketplace.
- README: one-line Tej Core install for PowerShell, bash and zsh.

## 0.8.0 (2026-10-15)

- New `cost-police` skill: finds where LLM tokens, metered services (Firebase, serverless, storage, SMS), and infrastructure as code (Terraform, CloudFormation, Pulumi, serverless.yml) waste money, and where one bug or abuser could run up the bill. Prices are fetched live from official pages and cited on every dollar figure. It refuses savings claims without real volume and model downgrades without a quality eval. Ships a standard-library scanner for billed call sites.
- New `promo-reel` skill: turns a real app into a short promo video from one HTML scene, in three modes: social ad, App Store or Play preview, and seamless landing-page loop. It captures real screens over adb, simctl, or Playwright, keeps a claims ledger so nothing invented reaches the screen, stops for your OK on the beat table, and checks the render against store and platform specs before delivery. Based on the ad-kit springs engine and renderer.
- The `tej` router now sends cost questions to `cost-police` and promo video requests to `promo-reel`.
- README rewrite: one-paste install, quick start, example sessions, a "which skill" table, and uninstall steps.

## 0.7.0 (2026-10-10)

- New `speed-dial` Claude Code plugin, the first hook plugin in this marketplace. A short prompt like "make the play store build" is matched by Jev (TypeSafe) against the commands you save in `.claude/speed-dial.json`, and the match starts in a new terminal window without waiting on the model. Anything else passes through unchanged. Bring your own `TYPESAFE_API_KEY`. Project files stay off until you type `speed-dial trust`.
- `validate.py` now also checks hook plugins listed in the Claude marketplace.

## 0.6.0 (2026-10-10)

- New `x-ray` skill: map a code file, a repo flow, or a concept into a Figma-style block diagram page. Clicking a block opens its file and line, signature, inputs and outputs, config, code excerpt, gotchas, and official docs. Ships a stdlib-only repo scanner, a graph validator and builder, and a self-contained canvas template that runs as a local file or a claude.ai Artifact.
- The `tej` router now sends map and diagram requests to `x-ray`.

## 0.5.0 (2026-09-10)

- New `tej` router skill: routes vague or voice-dictated invocations (tej stack, tay stack, tedge stack) to the right specialist skill.
- Built-in update check: every skill silently checks for a newer Tej Stack at most once per day and mentions available upgrades in one line, without blocking the task. Upgrade with `/plugin update tej-stack@tej-stack`.
- Added this changelog.

## 0.4.0 (2026-09-10)

- New `get-cited` skill: audit any website for AI answer-engine readiness (ChatGPT, Perplexity, Claude, Copilot, Google AI Overviews and AI Mode), with a proof per finding and hard, sourced refusals of AEO tactics that have no evidence (llms.txt, chunking, invisible schema, keyword stuffing). Grounded in Google's AI optimization guide, the GEO paper (KDD 2024), and 2025-2026 crawler and citation studies.

## 0.3.0

- New `big-o-police` skill: find and prove real algorithmic and data-structure wins, refuse the ones that do not pay.

## 0.2.0

- New `abstraction-police` skill: sweep for nearly-duplicated abstractions, drifted contracts, and premature abstractions.

## 0.1.0

- Initial release with `walkie-talkie` (feature audits through every affected actor) and `trace-failure` (causal failure explanations), dual Claude and Codex plugin manifests, direct installers, and CI validation on Linux and Windows.
