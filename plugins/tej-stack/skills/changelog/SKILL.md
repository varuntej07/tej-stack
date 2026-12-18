---
name: changelog
description: Write, rewrite or review release notes and CHANGELOG entries in a plain, specific house style, one verb-led line per change, written for the person using the product. Use when the user asks to write the changelog, draft release notes, add a CHANGELOG line, prepare notes for a version bump, write Play Store or App Store "What's new" text, clean up or rewrite notes that sound sloppy, cute, vague or like commit messages, or check notes before a release. Reads the repo's own changelog shape (headings, checker scripts, anything that parses the file) and keeps it, then applies the style inside it. Every line traces to a real commit or diff. Never commits, tags or publishes.
---

# Changelog

> **Update check (run silently before the task):** run `bash "<this skill's directory>/../../bin/check-update.sh"` and read its single `TEJ_STACK:` status line. If it reports `UPGRADE_AVAILABLE`, tell the user once, in one line, that a newer Tej Stack is available and they can upgrade with `claude plugin marketplace update tej-stack; claude plugin update tej-stack@tej-stack` and then `/reload-plugins` (changes listed in the repo's CHANGELOG.md), then continue this task normally. On `UP_TO_DATE` or `CHECK_SKIPPED`, or if the script is missing or errors, say nothing and continue. The check must never block, delay, or fail the task.

Release notes are a record, not an ad. The reader wants to know three things per line: what changed, where, and whether they have to do anything. Every line is a plain sentence that starts with a verb, names the exact thing the user touches, and says when it applies. No headlines, no personality, no adjectives doing the work a fact should do.

## 1. Read the repo's contract first

Before writing a word, find what the file must look like and who reads it:

1. The changelog's own header (format rules written at the top).
2. Any checker: search scripts and CI for `CHANGELOG` (a release gate that parses headings, word counts or bold titles).
3. Any downstream reader: release workflows that copy a section into a GitHub release, an email, an in-app "What's new", or a store listing. Find the parser and read what it extracts.
4. The last two released sections, to match punctuation, heading names and platform labels.

The repo's shape wins (headings, summary line, bold titles, word limits). The style rules in [references/house-style.md](references/house-style.md) apply inside that shape. If the user wants a different shape, name every reader that would break and stop for their word before changing it.

Then pick the product profile from [references/profiles.md](references/profiles.md): developer tool, desktop utility, team SaaS, plus plan-gated, trust-sensitive and store notes where they apply. The profile sets the detail level (every change or highlights), the unit and what each line must state. Say in one line which profile you picked and the repo evidence for it. When the repo has no changelog yet, propose a shape from the profile and wait for the user's OK before creating the file.

## 2. Gather the changes from evidence

- Range: from the last release tag (or the last dated section) to `HEAD`, plus uncommitted work the user says ships in this release.
- Source of truth: commits, merged PRs and the diff. Specs and tickets explain intent; the diff says what shipped.
- Keep only what a user of the product can see, use or feel. Drop CI, refactors, tests, docs, internal tools, dependency bumps with no visible effect.
- One feature that took ten commits is one line. Three lines about one feature become one.
- If a line cannot be traced to a commit or diff, do not write it. Say which item you dropped and why.

## 3. Write each line

Follow [references/house-style.md](references/house-style.md). The short version:

- One change, one sentence, about 10 to 25 words.
- Starts with the verb (`Added`, `Fixed`, `Improved`, `Changed`, `Removed`, `Deprecated`), or with the subject when the repo's group heading already carries the verb.
- A fix names the symptom the user saw and when it happened, not the new happy state.
- Names the real control, setting, command, plan or file in the product's own words.
- States scope: platform, plan, region, provider, "regression in X.Y.Z".
- Tells the user what to do when a change could surprise them: how to turn it off, what to re-enable.
- No mascot feelings, cute headlines, hype adjectives, motion words, exclamation marks, emoji, spec IDs, commit hashes or test counts.

## 4. Check before handing over

Run the checklist at the end of [references/house-style.md](references/house-style.md) over every line. Then run the repo's checker if it has one and report its output verbatim. A section that fails the checker is not done.

## 5. Rewriting existing notes

- Rewrite the unreleased section freely.
- Released sections are already published (release pages, emails, store listings). Show the rewrite and ask before touching them; never rewrite them silently.
- Keep every fact. A rewrite that loses a platform, a condition or an opt-out is wrong even if it reads better.
- Show a short before and after for the three worst lines so the user sees the standard.

## 6. Hand over

Give the section ready to paste or the edit made in place, the list of items dropped as internal with one reason each, and the checker result. Never commit, tag, push or publish; the user does that.
