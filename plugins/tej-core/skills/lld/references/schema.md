# LLD graph schema

One JSON file describes one map. `scripts/build.py` validates it, proves it against the source with `--root`, and injects it into the canvas page.
Every field except `title`, `nodes[].id` and `edges[].from/to` is optional. Leave a field out when you have no real value for it. The page hides empty sections.

## Top level

```json
{
  "title": "Chat Request Flow",
  "mode": "code",
  "plain": "You type a message. The app checks it is really you, finds the notes that match, asks the AI to answer, and shows the reply word by word.",
  "layout": "lanes",
  "subject": "POST /api/chat in acme-api",
  "summary": "Two or three plain sentences: what the flow does end to end, and where it starts and stops.",
  "root": "client",
  "groups": [{ "id": "api", "label": "Our server", "desc": "FastAPI routes in app/api" }, { "id": "rag", "label": "Memory search", "desc": "app/rag" }],
  "stickies": [{ "near": "retriever", "title": "Fewer than k", "text": "LIMIT runs before the score filter, so a reply can use fewer memories than asked." }],
  "nodes": [ ... ],
  "edges": [ ... ],
  "context": { "Repo": "acme-api", "Commit": "a1b2c3d", "Language": "Python 3.12" },
  "limits": ["Static read only. No runtime values were captured."],
  "sources": [{ "title": "FastAPI dependencies", "url": "https://fastapi.tiangolo.com/tutorial/dependencies/", "kind": "docs" }]
}
```

| Field | Meaning |
|---|---|
| `title` | A name of 2 to 4 words ("Checkout Flow"), never "Name: explainer". Becomes the page title. |
| `plain` | The whole story in 3 to 5 everyday sentences, for a ten-year-old. First thing on the intro panel. |
| `mode` | `code` (traced from source), `process` (any workflow with no code: a business process, plan, user journey, pipeline, runbook, incident), `concept` (a definition or idea), or `hybrid` (a concept or process tied to real code). |
| `subject` | What was mapped, in one line: a path, symbol, endpoint, or term. |
| `summary` | The expert's overview, under "Details" on the intro panel. Blank lines split paragraphs. |
| `layout` | `lanes` (default): one global left-to-right column per depth, so wires point right. `compact`: each lane restarts at the left edge. Use `compact` for phases that happen one after another (prefill then decode), so the map is not a wide staircase. |
| `root` | Node id where the flow starts. Loops are found by walking from here. |
| `groups` | Swim lanes, top to bottom, each `{id, label, desc}`. Name them by who owns the step in words a newcomer knows ("You", "The app on your PC", "Our cloud", "Finance team", "Saved data"); `desc` names the real code area or team. |
| `stickies` | Up to 3 yellow notes `{near, title, text}`, drawn under the shape `near` names, for rules a reader must not miss. |
| `context` | Key-value facts about the whole map. |
| `limits` | What the map does not cover, and what is inferred. Be honest here. |
| `sources` | Links that apply to the whole map. |

## Nodes (blocks)

```json
{
  "id": "retriever",
  "title": "retrieve_context()",
  "subtitle": "Finds matching memories",
  "kind": "function",
  "icon": "search",
  "plain": "The app looks through your old notes and picks the five that sound most like your message.",
  "group": "rag",
  "step": 4,
  "metadata": {
    "summary": "Embeds the user message and returns the 5 closest memory chunks above a score threshold.",
    "details": "Longer explanation. How the step works inside, edge cases, why it exists.\n\nSecond paragraph.",
    "location": { "file": "app/rag/retriever.py", "line": 15, "end_line": 48, "symbol": "retrieve_context" },
    "signature": "async def retrieve_context(user_id: str, text: str, k: int = 5) -> list[Chunk]",
    "inputs":  [{ "name": "text", "type": "str", "desc": "Raw user message", "example": "what did I say about my trip?" }],
    "outputs": [{ "name": "chunks", "type": "list[Chunk]", "desc": "Sorted by cosine similarity" }],
    "calls": [{ "id": "embed", "name": "embed()" }, { "id": "vdb", "name": "pgvector query" }],
    "config": { "k": 5, "min_score": 0.72, "EMBED_MODEL": "text-embedding-3-small" },
    "runtime": { "latency": "140 ms", "chunks returned": 5 },
    "runtime_source": "logs/app.log 2026-10-10 14:02",
    "code": "async def retrieve_context(user_id, text, k=5):\n    vec = await embed(text)\n    ...",
    "code_line": 15,
    "lang": "python",
    "notes": ["Called once per request.", "Results are not cached."],
    "gotchas": ["min_score is hard-coded; tune it per embedding model."],
    "sources": [{ "title": "pgvector README", "url": "https://github.com/pgvector/pgvector", "kind": "docs" }],
    "fields": { "Owner": "rag module", "Async": "yes" },
    "confidence": "verified"
  }
}
```

| Field | Meaning |
|---|---|
| `id` | Unique, stable, kebab or snake case. |
| `title` | The real name: function name with `()`, class or service name, the process step's own name, or the concept stage. |
| `subtitle` | 3 to 6 everyday words: what the step does. Shown under the shape. |
| `kind` | Sets the shape, color and default glyph. See the kind table below. |
| `icon` | Optional glyph that says it better than the kind's default. See the glyph list below. |
| `plain` | 1 to 2 sentences a ten-year-old follows, no jargon. Shown by Play and first in the details view. |
| `group` | A `groups[].id`. Blocks with no group go to a lane at the bottom. |
| `step` | Order in the main path (1, 2, 3...). Drives the step-through buttons. Leave it off side branches. |
| `rank` | Optional column override (0 = leftmost). Normally computed from the edges. |
| `x`, `y` | Optional fixed position in pixels. Normally computed. |

### Metadata fields

| Field | Inspector section | Rule |
|---|---|---|
| `summary` | What it does | Required in practice. 1 to 2 sentences. |
| `details` | How it works | Optional depth. Blank lines split paragraphs. |
| `location` | Location | `file` relative to the repo root, `line` and `end_line` as integers. Copy button copies `file:line`. |
| `signature` | Signature | Exact text from the source. |
| `inputs`, `outputs` | Inputs / Outputs | Objects with `name`, `type`, `desc`, `example`, or plain strings. |
| `calls`, `uses` | Calls and uses | Strings or `{id, name}`. A matching node id becomes a clickable chip. |
| `config` | Config and parameters | Env vars, constants, flags, hyperparameters, with their values. |
| `runtime` | Runtime values | Only values you actually observed. Always set `runtime_source`. |
| `code` | The code | A short excerpt, 5 to 30 lines, copied from the source. |
| `code_line` | The code | The file line the excerpt starts at. Needed whenever it is not `location.line`; `build.py --root` names the right number. |
| `formula` | Formula | For concept mode. Plain text math, for example `softmax(QKᵀ/√d_k)·V`. |
| `example` | Example | A string or an object (shown as JSON). |
| `fields` | Details | Any extra key-value facts. |
| `notes` | Notes | Bullet list. |
| `gotchas` | Gotchas | Bullet list of risks, bugs, and traps. |
| `sources` | Sources and docs | `{title, url, kind}` where kind is `docs`, `code`, `paper`, `spec`, or `article`. |
| `confidence` | badge next to the title | `verified` (you read the code or the doc) or `inferred` (you deduced it). |

### Kinds and shapes

The kind picks the shape, so pick it by what the step *is*. The same kinds serve code and
non-code maps: a manager's sign-off is `human`, a compliance check is `guard`, a spreadsheet is
`file`, a vendor is `service`.

| Kind | Shape | Color | Use for |
|---|---|---|---|
| `trigger`, `entry`, `route` | start pill, rounded on the left | orange | Where it starts: a user action, request, event, schedule, a customer's order |
| `function`, `method`, `class`, `module`, `component`, `hook`, `action`, `concept`, `formula` | rounded square | indigo | A step that does one job |
| `step`, `middleware`, `config` | rounded square | slate | Generic stages, cross-cutting layers, settings |
| `decision` | diamond | pink | A branch: done or not, approved or not, hit or miss |
| `loop` | ring | cyan | The thing that repeats: a turn loop, a retry, a review cycle, a sprint |
| `datastore`, `cache`, `data` | cylinder | amber | Where data or records are kept |
| `queue` | stack | amber | Queues, backlogs, inboxes |
| `file` | page with a folded corner | green | A file, document, form, contract or prompt |
| `model`, `ai` | circle | purple | An AI or ML model |
| `service`, `external` | cloud | blue | Third-party services, vendors, other teams' systems |
| `human` | speech bubble | teal | A person is asked, approves, reviews or answers |
| `guard` | shield | slate | Validation, auth, permission, budget, compliance and safety gates |
| `error` | octagon | red | Failure paths that matter to understanding the flow |
| `output` | finish pill, rounded on the right | green | What the user or customer finally gets |
| `test` | rounded square | green | Tests and QA |

Glyphs for `icon`: bolt, code, question, loop, database, file, sparkle, cloud, person, chat,
shield, x, flag, camera, eye, list, check, pointer, keyboard, clock, lock, folder, send, sliders,
play, search, pencil, server, layers, sigma, globe, warning, plug, bell, image, mic, ruler, stop,
info. An unknown name falls back to the kind's glyph.

## Edges (arrows)

```json
{ "from": "router", "to": "retriever", "label": "text, user_id", "kind": "call" }
```

| Field | Meaning |
|---|---|
| `from`, `to` | Node ids. |
| `label` | What moves along the arrow: arguments, data type, event name, or condition. Keep it under 30 characters. |
| `kind` | `call` (solid, default), `data` (dashed), `async` (dotted: queue, event, background task), `return` (fine dots), `conditional` (solid, put the condition in `label`), `loop` (dashed cyan, runs back underneath). |

Back edges are found by walking from `root`; `kind: "loop"` forces one. Loops are drawn under
the shapes, each on its own track.
