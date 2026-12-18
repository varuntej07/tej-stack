# House style for release notes

## The shape of one line

```
- <Verb> <the exact thing> <what changed> <when or where it applies>
```

Examples:

- `Added a keyboard shortcut, Ctrl+Shift+E, to export the open note as PDF`
- `Fixed uploads stopping when the laptop sleeps while a file is still sending`
- `Changed animations to hold still when the system Reduce Motion setting is on. To bring them back, turn off Reduce motion in Settings > Display`
- `Fixed search returning no results after a folder is renamed (regression in 3.2.0)`

## Rules

1. **One change per line, one sentence.** Two facts that ship together and read as one action may share a line with "and". A second sentence is allowed only for what the user should do ("To turn it off, ...").
2. **Lead with the verb.** `Added` (new capability), `Fixed` (it was broken), `Improved` (same thing, measurably better), `Changed` (behavior differs and a user could be surprised), `Removed`, `Deprecated`. Pick by what the user experiences, not by the size of the diff. When the repo groups lines under `### Added` / `### Fixed` style headings, drop the verb and start with the subject, since the heading says it.
3. **A fix describes the bug, not the cure.** Say what the user saw go wrong and the condition that triggered it. `Fixed the call hanging up a few seconds after the answer when started with the wake word`, not `Wake calls stay open`. The reader is scanning for the bug they hit; the happy state does not tell them whether it was theirs.
4. **Name the real thing in the product's own words.** The button label, the settings path (`Settings > General`), the command, the key, the plan name. Put anything the user types or configures in backticks.
5. **State the scope.** Platform, OS version, plan, provider, region, account type: `on macOS`, `on Windows only`, `on the Pro plan`, `except on third-party providers`. One convention per file: either a prefix (`Windows: Fixed ...`) or a trailing clause, never both.
6. **Say what the user must do.** When a change could surprise someone, end with the way out: how to turn it off, which setting brings the old behavior back, what to re-grant. Mark anything that breaks existing setups `(breaking)`.
7. **Credit regressions.** A bug a recent release introduced ends with `(regression in X.Y.Z)`. It tells users the fix is the one they were waiting for and keeps the team honest.
8. **Numbers when the number is the change.** `now leaves after 6 seconds instead of 15`, `starts in about 1 second`, `10 credits to start and 2 per step instead of 100 per 30 steps`. Never a number that is not measured.
9. **No personality.** The product is not a character in its own changelog. No feelings or pronouns for an assistant or mascot (`X knows`, `he`, `she`, `loves`), no headline-style puns, no `!`, no emoji, no `we're excited`, no `you'll love`.
10. **No hype adjectives or motion words.** Cut `seamless`, `magical`, `powerful`, `beautiful`, `delightful`, `smart`, `blazing`, `effortless`, `brand new`, `finally`, `now even better`. Cut `flies out`, `springs in`, `glows`, `celebrates` unless the animation itself is the change, then describe it flatly (`shows a short confetti animation once`).
11. **No internals.** No spec or ticket IDs, commit hashes, test counts, deploy order, internal component names, model or vendor names the user never picks. Those belong in the PR or a release log, not the changelog. Public issue links are fine.
12. **Merge siblings.** One feature delivered in three parts is one line, or one `Added` line plus one line per surface. Never three lines with three headlines for one idea.
13. **Order.** Added, then Fixed, then Improved, Changed, Removed, Deprecated. Within each, the most-used surface first. Lines that apply to one surface only go at the end, grouped under that surface's prefix.
14. **Length.** Aim for 10 to 25 words. Over 30, split it or cut the clause the user does not need.
15. **Tense and voice.** Past-tense verb at the start, present tense after it. Active voice. Second person (`you`) only where it names an action the user takes.
16. **Major and minor releases** use the same line format. If the repo's shape has a summary line, it is a plain list of the two or three biggest changes, under 140 characters, no slogan: `Autocomplete and the wake word on macOS, notification buttons, and notes for Zoom calls in the browser`. Not `Mac catches up`.
17. **Store notes** (Play "What's new", App Store "What's New in This Version") follow the same rules in short bullets, inside the store's limit (Play: 500 characters per language). Name only features that run on that platform. `Plus a few smaller fixes` is acceptable as the last bullet only if there really are fixes left out.

## When the repo uses bold titles

Some repos require `- **Title.** Sentence.` (a release email or page renders the title). Keep the shape and make the title a plain noun label of the area, two to five words, never a sentence or a pun:

| Bad title | Good title |
| --- | --- |
| `**Your inbox finally gets you.**` | `**Inbox sorting.**` |
| `**A little party when you upgrade.**` | `**Upgrade confirmation.**` |
| `**The assistant knows you called.**` | `**Voice activation reply.**` |
| `**Popups leave when you're done.**` | `**Popup dismissal.**` |

The sentence after it still follows every rule above.

## Before and after

| Before | After | What was wrong |
| --- | --- | --- |
| `Sync just got way faster!` | `Improved sync: a 1,000-note library now syncs in about 4 seconds instead of 20` | Hype, no number, no scope |
| `Notes stay put.` | `Fixed notes moving to the top of the list when you open them on another device` | Describes the cure, not the bug |
| `The assistant knows when your meeting starts.` | `Added a reminder card 10 minutes before each calendar event, with open items from your last meeting with the same people` | Mascot feelings, no specifics |
| `Fixed a bug with exports (SPEC-export-v2, 3f9a1c2).` | `Fixed PDF export dropping images wider than the page on Windows` | Internals, no symptom, no scope |
| `New dark mode, new icons, and a smoother editor.` | Three lines: `Added a dark theme in Settings > Appearance`, `Changed the toolbar icons ...`, `Improved typing latency in long documents ...` | Three changes in one line |
| `Quick actions by voice.` + `Quick actions by typing.` + `More quick actions.` | `Added quick actions: ask by voice or in chat to click, type, scroll or switch windows, and it asks before anything it sends` | One feature as three lines |

## Checklist (run over every line)

- [ ] Starts with a verb, or with the subject under a verb heading.
- [ ] Says one change.
- [ ] A fix names the symptom and the condition.
- [ ] Names the real control, setting or command.
- [ ] Scope stated when it is not every platform and plan.
- [ ] A surprising change says how to undo it.
- [ ] No mascot feelings, puns, `!`, emoji, hype adjectives or motion words.
- [ ] No spec IDs, hashes, test counts or internal names.
- [ ] 30 words or fewer.
- [ ] Traces to a commit or diff in this release's range.
- [ ] The repo's own checker passes.
