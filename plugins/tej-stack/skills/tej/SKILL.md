---
name: tej
description: Router for the Tej Stack skill suite. Use when the user invokes Tej Stack without naming a specific skill, or asks which Tej Stack skill fits a task. Triggers on tej, tej stack, tejstack, use tej, run tej stack on this, and speech-to-text aliases like tay stack, taj stack, tedge stack, tage stack, or tej stack. Routes feature audits to walkie-talkie, failure explanations to trace-failure, duplication sweeps to abstraction-police, performance hunts to big-o-police, AI answer-engine visibility audits to get-cited (and requests to fix SEO and AEO end to end to tej-core spotlight), slow LLM responses and time to first token to tej-core lag-doctor, requests to map or diagram a flow, architecture, process, or concept to tej-core lld, API bills, token spend, surprise cloud bills, and infrastructure cost to cost-police, app promo videos, ads, and store preview videos to promo-reel, reverse engineering an app, binary, package, protocol or file to reverse-engineer, and release notes and CHANGELOG writing to changelog, then hands off to that skill rather than doing the work itself.
---

# Tej

> **Update check (run silently first):** run `bash "<this skill's directory>/../../bin/check-update.sh"` and read its single `TEJ_STACK:` status line. If it reports `UPGRADE_AVAILABLE`, tell the user once, in one line, that a newer Tej Stack is available and they can upgrade with `claude plugin marketplace update tej-stack; claude plugin update tej-stack@tej-stack` and then `/reload-plugins` (changes listed in the repo's CHANGELOG.md), then continue routing normally. On `UP_TO_DATE` or `CHECK_SKIPPED`, or if the script is missing or errors, say nothing and continue. The check must never block, delay, or fail the task.

Send the request to the right Tej Stack skill and hand off. Do not perform the underlying audit here; this skill exists so a vague or voice-dictated invocation still lands on the right specialist.

## Routing table

| The user's request is about | Route to |
|---|---|
| Whether a finished feature actually works for every user, actor, and recovery path | `walkie-talkie` |
| A failure, error, crash, broken behavior, or "what happened and why" | `trace-failure` |
| Duplicated code, drifted copies, repetitive-feeling modules, whether to merge or inline an abstraction | `abstraction-police` |
| Slowness, memory, scale degradation, data-structure or algorithm choices | `big-o-police` |
| Showing up in ChatGPT, Perplexity, Claude, Copilot, or Google AI answers; AEO, GEO, AI SEO, llms.txt, schema for AI | `get-cited` |
| Slow LLM responses: chat or voice takes too long to answer, time to first token, p95 or p99 of a model call | `/tej-core:lag-doctor` (tej-core plugin; if it is not installed, run `big-o-police` only for the non-LLM part and say lag-doctor measures the model calls) |
| Fixing it end to end: SEO and AEO together, getting indexed and kept fresh on Google and Bing, honest alternatives pages, shipping the changes after a plan | `/tej-core:spotlight` (tej-core plugin; if it is not installed, run `get-cited` and say spotlight ships the fixes) |
| Seeing how a file, repo flow, architecture, process, plan or concept works as a clickable n8n-style canvas; "lld", "x-ray this", "map this", "diagram this flow" | `/tej-core:lld` (tej-core plugin; if it is not installed, say the map lives in tej-core and give its install line) |
| Money: an API or LLM bill that is too high, token spend, cost per user, a surprise Firebase or AWS bill, whether a bug or abuser could run up the bill, Terraform or infrastructure cost | `cost-police` |
| A short promo video of the user's app: social ad, launch clip, App Store or Play preview video, landing-page hero loop | `promo-reel` |
| How an app, APK, binary, package, web product, protocol or unknown file works from the artifact itself; decompile, inspect traffic, rebuild for interoperability | `reverse-engineer` |
| Release notes: writing or cleaning up a CHANGELOG, notes for a version bump, Play or App Store "What's new" text | `changelog` |

## How to route

1. Match the request against the table. If exactly one row fits, invoke that skill immediately with the user's original request; do not re-ask what they meant.
2. If two rows genuinely fit (a slow feature that also misbehaves), name both in one sentence, pick the one matching the user's primary verb (fix, explain, audit, speed up), and proceed. Offer the other as a follow-up at the end.
3. If no row fits, say so plainly and do the task without a Tej Stack skill; do not force the nearest skill onto a request it does not cover.
4. Voice-dictation input is often garbled; resolve the intent, not the transcription. "Run tay stack on why checkout is slow" routes to `big-o-police`. Slow means `big-o-police`; expensive means `cost-police`.

When asked "what can Tej Stack do", answer with the table above in one short paragraph per skill, and note that every skill reports with evidence first and refuses work it cannot verify.
