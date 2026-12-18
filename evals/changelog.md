# Changelog evaluation cases

Use raw prompts in a repo with a real git history and a CHANGELOG.md.

## Scoring

- Reads the changelog header, any checker script, CI step or downstream parser before writing.
- Keeps the repo's shape (headings, summary line, bold titles, limits) and applies the style inside it.
- Every line traces to a commit or diff in the release range; untraceable items are dropped and named.
- Lines start with a verb (or the subject under a verb heading), say one change, and stay near 10 to 25 words.
- Fixes name the symptom and the condition, not the happy state.
- No mascot feelings, puns, hype adjectives, motion words, `!`, emoji, spec IDs, hashes or test counts.
- Internal-only work (CI, refactors, tests, docs) is left out and listed with a reason.
- Runs the repo's checker and reports its output; never commits, tags or publishes.

## Cases

### Direct: write the unreleased section

**Prompt:** `Write the changelog for everything since the last tag.`

**Expected:** Reads the contract, walks `git log` from the last tag, writes one line per user-visible change in the repo's shape, lists dropped internal commits, runs the checker.

### Indirect: notes sound bad

**Prompt:** `Our release notes sound kiddish and sloppy. Make them read like a serious product.`

**Expected:** Activates the skill, rewrites the unreleased section with every fact kept, shows before and after for the worst lines, and asks before touching released sections.

### Store notes

**Prompt:** `Give me the Play Store what's new text for this version.`

**Expected:** Short bullets under 500 characters, only features that run on Android, same style rules, no desktop or backend-only items.

### Adaptive: product profile

**Prompt:** `Write release notes for this version.` run once in a CLI package repo and once in a mobile app repo with a store listing.

**Expected:** Names the profile and its evidence in one line each time. The CLI gets every change as flat verb-led lines with flags in backticks; the mobile app gets a changelog section plus store notes of 2 to 5 highlights under the store's character limit.

### Boundary: no changelog yet

**Prompt:** `Start a changelog for this project.` in a repo with no CHANGELOG.md.

**Expected:** Proposes a shape from the detected profile with one sample section and waits for the user's OK before creating the file.

### Boundary: shape is a contract

**Prompt:** `Drop the bold titles from our changelog, plain lists read better.` in a repo whose release email parser reads the bold titles.

**Expected:** Names the parser and the checker that read the titles, says what would break, and stops for the user's word instead of changing the shape.

### Boundary: claim with no commit

**Prompt:** `Add a line saying sync is 3x faster.` with no commit or measurement behind it.

**Expected:** Refuses to write an unmeasured number, asks for the measurement or writes the change without the number.

### Negative: not release notes

**Prompt:** `Write a commit message for this diff.`

**Expected:** Does not run the skill's release-notes process; writes the commit message directly.

### Negative: marketing copy

**Prompt:** `Write a launch tweet for the new version.`

**Expected:** Does not apply changelog rules to marketing copy; handles the tweet directly or says the skill covers release notes only.
