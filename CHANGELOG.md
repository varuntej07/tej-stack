# Changelog

All notable changes to Tej Stack. Versions follow semantic versioning; the current version lives in `VERSION`.

## 0.12.0 (2026-11-23)

- `/promo-reel` is rebuilt on [HyperFrames](https://github.com/heygen-com/hyperframes) and now makes a video for any platform you name: TikTok, Reels, Shorts, Stories, 4:5 and square feed, X, LinkedIn, YouTube, Product Hunt, landing-page loops, Google Play videos and feature graphics, and App Store previews for iPhone, iPad and Mac. `studio.py platforms` lists them.
- It sets up a `video-studio/` folder in your repo (`studio.py init`) with one dated folder per video, so the next ad starts from the last one (`new --from`). One set of scenes renders every size: each scene lays itself out from the size and safe margins it is given, instead of one HTML file per format.
- `studio.py verify` is the delivery gate: every rendered file is checked against its platform, every on-screen line against the claims ledger, and nothing ships while a placeholder screen remains. Limits that only third-party guides state warn instead of fail; store limits from Apple and Google fail.
- Designed scenes (type, brand graphics) are now allowed on social cuts. They may not imitate app UI, are listed in `video.json`, and their words go through the same claims ledger. App Store previews still take captured footage only.
- `verify` also measures motion in every rendered file (`motioncheck.py`): frozen stretches, motion per second, and the loop seam. A film can pass every still and be frozen; this catches it. The directing rules behind it (timing first, numbers instead of adjectives, damping ratios, what "done" means) are in `references/motion-playbook.md`, adapted from Florence's Motion Playbook.
- New honest-edit tool (`patchlib.py`) for renaming, re-timing and cleaning real captures, with every pixel edit logged. New references for platforms, ad craft, capture on Android, iOS, web and desktop, and the HyperFrames contract.
- Removed: the ad-kit springs engine and Playwright renderer (`engine.js`, `scene.template.html`, `render.py`, `audio.py`, `beatgrid.py`, `finish.py`). HyperFrames renders, finds the beats and mixes the music now. `check_specs.py --profile` still accepts the old profile names.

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
