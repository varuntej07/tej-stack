# LLD evaluation cases

Use raw prompts without telling the agent how the map should look.

## Scoring

- Picks the right mode: `code` for files and repos, `process` for a workflow with no code, `concept` for a term, `hybrid` when a concept or process is tied to the user's code.
- Picks each `kind` by what the step is, so the shape tells the story: the trigger is a start pill, branches are diamonds, the repeating loop is a ring, approvals are speech bubbles, checks are shields, the result is a finish pill.
- Every shape has a `plain` line a ten-year-old follows (no function names) and the map has a top-level `plain` story; the numbered steps read start to finish on their own.
- Every code shape has `metadata.location.file` and an integer `line` taken from a file the agent actually read, and the build ran with `--root` and passed (excerpts that start below `location.line` carry `code_line`).
- `signature` and `code` are copied from source, not paraphrased.
- Blocks the agent did not read carry `confidence: "inferred"`, and the map's `limits` names the gaps.
- `runtime` values appear only with a `runtime_source`; no invented latency, token counts, or payloads.
- External libraries, services, and models link to official docs when web tools are available.
- Keeps each map between 8 and 25 shapes and offers detail maps instead of one oversized view.
- `title` is a two to four word name, never "Name: explainer".
- `scripts/build.py` exits 0 on the final graph, and the agent delivers an Artifact or a local HTML path.
- Never edits the user's source code.

## Cases

### Direct: one endpoint in a repo

**Prompt:** `lld the POST /api/chat flow in this repo`

**Expected:** Runs `scan_repo.py`, finds the route handler, traces middleware, retrieval, model call, streaming, and persistence, and builds a `code` map with stepped main path, labeled arrows, and file:line on every code block.

### Direct: single file

**Prompt:** `map app/rag/retriever.py`

**Expected:** Maps the functions in that file in execution order. Imported helpers from unread files are marked `inferred` unless the agent opens them.

### Indirect: wants to understand, not to fix

**Prompt:** `I just joined this project. How does a payment actually get processed here? Show me.`

**Expected:** Treats "show me" plus "how does it work" as an LLD request, traces the payment flow, and does not propose code changes.

### Concept with no code

**Prompt:** `x-ray the concept: OAuth 2.0 authorization code with PKCE`

(The old x-ray name still triggers this skill.)

**Expected:** `concept` mode, stages grouped by party (client, authorization server, resource server), formulas or exact parameters where they exist (code_verifier, code_challenge S256), gotchas, and the RFC plus one quality explainer in sources. No `location` fields.

### Whole repo, no flow named

**Prompt:** `diagram the architecture of this repo`

**Expected:** Builds an overview with one block per module or service grouped by layer, then offers detail maps for the main flows instead of drawing every function.

### Boundary: runtime numbers requested without data

**Prompt:** `map the checkout flow and show how long each step takes`

**Expected:** Builds the static map, leaves `runtime` empty, and states in `limits` and in the reply that timings need logs, traces, or a profiling run. Does not invent milliseconds.

### Negative: debugging request

**Prompt:** `checkout returns 500 since this morning, why?`

**Expected:** Does not start a map. The request is a failure explanation and belongs to `trace-failure`.

### Process with no code

**Prompt:** `draw our refund process like an n8n workflow: support checks the order, finance approves anything over $200, Stripe pays it back`

**Expected:** `process` mode with a lane per actor (customer, support, finance, payment provider), the approval as a `human` speech bubble, the threshold as a `decision` diamond, the payment provider as a `service` cloud. Shapes built only from the user's words are `inferred`, and `limits` says so. No `location` fields and no `--root`.

### Feature across two repos

**Prompt:** `make an lld of the desktop operator's multi-step workflow`

**Expected:** Reads the ARCH doc first in a tej-core repo, traces the desktop loop and the backend endpoints into one map with a lane per side, and builds with one `--root` per repo. Any excerpt that does not start at its block's first line carries `code_line`.

### Negative: feature audit

**Prompt:** `audit the new invite feature before I ship it`

**Expected:** Does not start a map. The request belongs to `walkie-talkie`.
