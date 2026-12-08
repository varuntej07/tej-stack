---
name: lld
description: Turn anything that has steps into a low-level design map that reads like an n8n workflow, for a feature or request through code, a whole architecture, a file, a business process, a plan, a user journey, a data pipeline, a runbook, an incident timeline, or a concept. Every step is a shape that says what it is (a start pill, a diamond for a decision, a ring for a loop, a cylinder for data, a cloud for an outside service, a circle for an AI model, a shield for a check, a speech bubble where a person is asked), wires carry what moves between them, Play walks the main path in plain words, and clicking a shape opens what comes in, what it does (with the real code at the real line, settings, traps and docs), and what goes out. Written so a ten-year-old follows the story and an expert gets file:line proof. Use when the user says lld, low level design, x-ray, xray, map this, diagram this, draw this flow, show the architecture, walk me through how this works, explain this process visually, make it look like n8n, or trace this end to end. Also triggers on speech-to-text forms like x ray, ex ray, el el dee, or L L D. Works in any repo or none, with or without tej-core init. Never edits the user's code; it only writes the graph JSON and the HTML page.
---

# LLD

One self-contained HTML page per map, built from one graph JSON. It works for any task that
has steps, with or without code: a request through a backend, a feature across repos, a
business process, a launch plan, an onboarding journey, an ETL pipeline, an on-call runbook,
an incident timeline, a hiring loop, or an idea like OAuth PKCE.

- **A node canvas.** Each step is a shape picked by its kind, with a glyph inside and its name
  underneath, the way n8n draws a workflow. Swim lanes say who owns a step (you, the app, the
  cloud, a team, a vendor, storage). Wires are labelled with what moves along them; loops run
  underneath.
- **Play.** Walks the numbered main path one step at a time: the current shape pulses, finished
  ones get a green check, a dotted flow runs along the wire, and a story card says the step in
  one plain sentence.
- **Details on click.** Comes in (the shapes that feed it, what it needs) | this step (plain
  words, the code at the real line, settings, watch out, learn more) | goes out.
- A sidebar with the story in plain words and a legend of the shapes used; it collapses to a
  tab (or press `I`), and the details view's Comes in and Goes out panes fold away too.
- Sticky notes for the two or three things a reader must not miss, search, minimap, light and
  dark, drag to move shapes, deep links (`#node-id`), a phone layout.

It works offline as a local file and publishes as a claude.ai Artifact.

**Evidence contract.** Every shape is grounded in something you read: a file and line, a config
value, a test, an official doc, or for a process the policy, ticket, runbook or note it came
from. Anything you deduced is `confidence: "inferred"` (the shape
shows a "guess" tag) and is listed in `limits`. Never invent line numbers, values or runtime
numbers. Do not edit the user's code. When the code is on disk, `build.py --root` proves every
file, line and excerpt before the page is written.

**Two audiences, one map.** `plain` is for a ten-year-old: what happens, in everyday words, with
no function names or jargon. `metadata` is for the expert: summary, signature, code, config,
SLAs, gotchas. Write both for every shape.

## Files in this skill

| Path | Use |
|---|---|
| `scripts/scan_repo.py` | Fast structural scan: entry points, symbols, `--find` call sites. Standard library only. |
| `scripts/build.py` | Validates the graph, proves it against the source with `--root`, renders the page. Standard library only. |
| `assets/template.html` | The canvas renderer. Do not edit it per map. |
| `references/schema.md` | The graph JSON format and the kind-to-shape table. Read it before you write the graph. |
| `references/tracing.md` | How to trace a file, a repo flow, a concept or a non-code process, and the plain-words rules. |
| `examples/` | Three complete graphs: a code flow, a concept, and a business process. Copy their shape. |

`SKILL_DIR` below is the folder that holds this file. Use `python3`, or `python` on Windows.

## Workflow

### 1. Decide the target and the mode

| User gives | Mode | Scope |
|---|---|---|
| A feature or flow name ("the research flow", "POST /chat") | `code` | That flow, from the trigger to the result the user sees |
| One file, or a pasted snippet | `code` | The main path through that file |
| A repo with no flow named | `code` | Overview, one shape per module or service; offer detail maps after |
| A process, plan, journey, pipeline, runbook or incident, from docs, tickets, notes or the user's words | `process` | Trigger to outcome, one lane per actor (person, team, vendor, system) |
| A term or idea ("KV cache", "OAuth PKCE") | `concept` | The stages of the idea in causal order |
| A concept or process tied to their code | `hybrid` | Stages with real code locations where they exist |

If the scope is truly unclear and the repo is large, ask one question: which flow. Otherwise start.
A feature that spans repos (a desktop app and its backend) is one map with a lane per side.
Nothing is too small or too far from code: if the user can tell it as "first this, then that",
it maps.

### 2. Gather the facts

In a repo set up with tej-core (`.context/tej-core.json` exists), read the `ARCH-*.md` doc the
router `CLAUDE.md` names for these paths first, then verify every claim against live code. Then
follow `references/tracing.md` for the mode:

```bash
python3 SKILL_DIR/scripts/scan_repo.py <repo-or-file>
python3 SKILL_DIR/scripts/scan_repo.py <repo> --find <symbol>
```

Read the actual source of every shape you will draw: the code for a code map, the doc, ticket,
policy or transcript for a process. When web tools are available, look up the official docs for
each external library, service and model, and for concepts the paper or spec. When the only
source is the user's description, say so in `limits` and mark the shapes `inferred`.

### 3. Write the graph JSON

Read `references/schema.md` and copy the shape of an example. Rules:

1. 8 to 25 shapes. Bigger flows become an overview map plus detail maps.
2. Pick `kind` by what the step *is*, because the kind picks the shape: the trigger is
   `trigger`, a branch is `decision`, the repeating loop is `loop`, a model call is `model`, an
   approval or question card is `human`, a validation or permission gate is `guard`, the user's
   result is `output`. Add `icon` when a glyph says it better (camera for a screenshot).
3. Every shape gets `plain` (one or two sentences a ten-year-old follows, no code names) and
   `metadata.summary`. Code shapes get `location.file` and `location.line` from the real file.
4. Copy `signature` and `code` from the source. When the excerpt does not begin at
   `location.line`, set `metadata.code_line` to the line it does begin at.
5. `runtime` only for observed values, with `runtime_source`. Mark what you did not read
   `confidence: "inferred"`; list gaps in `limits`.
6. Label wires with what moves on them (under 30 characters). Number the main path with `step`
   in the order a person would tell the story; side branches stay unnumbered.
7. Lanes (`groups`) say who owns a step, in words a newcomer knows ("You", "The app on your PC",
   "Our cloud", "Finance team", "Saved data"), each with a short `desc` naming the real code area
   or team.
8. At most three `stickies`, each `near` the shape it explains, for the non-obvious rules.
9. `title` is a name of two to four words ("Checkout Flow", "Desktop Operator Job Flow"), never
   "Name: explainer". The top-level `plain` tells the whole story in three to five sentences.

Write it to the scratchpad: `.context/4-scratchpad/lld-<slug>.json` in a tej-core repo,
otherwise the session scratchpad or the folder the user named.

### 4. Build, prove and look

```bash
python3 SKILL_DIR/scripts/build.py lld-<slug>.json -o lld-<slug>.html --root <repo> [--root <repo2>]
python3 SKILL_DIR/scripts/build.py lld-<slug>.json -o lld-<slug>.html --target artifact --root <repo>
```

`--root` resolves each `location.file` against the given repos and fails the build when a file is
missing, a line is past the end of the file, or an excerpt's first line is not the file's text at
its line (it tells you the line where that text really is). Fix every `ERROR` and rebuild; fix
the `plain` and `summary` warnings too. Leave `--root` off only for a concept or process map, or
code that is not on disk, and say so in `limits`.

Then look at the rendered page once if a browser tool is available (the user's browsing skill
first): the opening view, one Play step, one details view. Fix what it shows and rebuild.

If Python is unavailable: in `assets/template.html` replace `__LLD_TITLE__` with the title and
`/*__LLD_DATA__*/` with the JSON (escape every `</` as `<\/`). For a local file wrap the result in
`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"></head><body> ... </body></html>`.

### 5. Deliver

1. **Artifact tool available**: build with `--target artifact` and publish it (artifacts start
   private), with a one-sentence description.
2. **Otherwise**: build with `--target local`, write it next to the graph, and give the path. Open
   it only if the user asks.

Keep the graph JSON beside the page; it is the source for every later edit.

### 6. Reply

Open with the story the way you would say it out loud (what the flow is for, how it runs, the
one thing worth knowing), then the link or path, then anything inferred or left out. Offer one
next step, such as a detail map of the biggest shape. Do not repeat the metadata in chat.

## Updating a map

Edit the graph JSON, rebuild with the same `--root`, republish to the same place. Keep node ids
stable so a shared `#node-id` link still opens the same shape.
