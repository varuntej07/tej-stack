# ARCH: tej-stack skills pack

Scope: the `tej-stack` plugin, nine evidence-first skills (`reverse-engineer` added in 0.13.0, `changelog` in 0.16.0) plus the `tej` router, their evals,
and the update check. Resilience profile: **Resilient** (skills), **FastFail** (`bin/check-update.sh`).
Sources: live code read on 2026-12-08; paths relative to the repo root.

## 1. ASCII Block Diagram
```
user prompt ("tej ...", "/trace-failure", plain words)
      │
      ▼
Claude Code / Codex skill matcher ── reads each SKILL.md frontmatter description
      │                                   │
      ▼                                   ▼
plugins/tej-stack/skills/tej  ──route──► plugins/tej-stack/skills/<skill>/SKILL.md
  (update check, routing table)              ├─ references/*.md   (detail, loaded on demand)
      │                                      ├─ scripts/          (cost-police, promo-reel)
      ▼                                      ├─ assets/           (walkie-talkie, promo-reel)
bin/check-update.sh ──HTTPS──► raw VERSION   └─ agents/openai.yaml (Codex display + default prompt)
  (24 h throttle, ~/.tej-stack/)
evals/<skill>.md  ── prompts + expected behavior, run by hand
```

## 2. End-to-End User Data Flow
1. The host matches the prompt against each skill's `description` frontmatter; validation
   requires `name` to equal the folder and a non-empty description (`scripts/validate.py:160-164`).
2. A vague "tej" prompt loads `plugins/tej-stack/skills/tej/SKILL.md`, which first runs
   `bin/check-update.sh` silently (`tej/SKILL.md:8`), then matches the routing table
   (`tej/SKILL.md:12-26`) and hands off without doing the work (`:10`, `:30-33`).
3. `check-update.sh` reads the local version from `.claude-plugin/plugin.json` (`:17-22`), reuses
   a cached remote version under 24 h (`:33-46`), else fetches `VERSION` from GitHub (`:11`), and
   prints exactly one `TEJ_STACK:` line (`:4-7`). A cached `failed:<reason>` (written by tej-core
   `update.sh`) is refetched, never reused. The user's answer to tej-core's update question applies
   here too: `update-mode` `never` or `always` prints `CHECK_SKIPPED disabled|auto_update`, a
   snoozed version prints `CHECK_SKIPPED snoozed` (SPEC-update-prompt).
4. The chosen skill's `SKILL.md` runs; it links into its own `references/` (links must resolve
   inside the plugin, `scripts/validate.py:168-171`).
5. Installers copy every skill folder into `~/.claude/skills/<name>` or `~/.codex/skills/<name>`
   (`scripts/install.sh:85-91`), the plugin route installs through the marketplace.

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| Skill load | n/a | unmeasured | SKILL.md (+ references on demand) | none | host |
| Update check | inside the router's first step | unmeasured | `~/.tej-stack/last-update-check` | same file | 24 h |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| check-update.sh fetch | FastFail | curl/wget timeout in script | 0 | `CHECK_SKIPPED <reason>` | n/a | silent by contract (`tej/SKILL.md:8`) |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- Every skill folder has `SKILL.md`, `agents/openai.yaml` and `evals/<name>.md`, or validation
  fails (`scripts/validate.py:157-182`).
- No `[TODO` or `PLACEHOLDER` in a SKILL.md (`scripts/validate.py:166-167`).
- A new tej-stack skill gets a row in the router table and in `docs/skills.md`, or a vague
  "tej" prompt never reaches it.
- Skills report with evidence and refuse unverifiable claims; the router says so when asked what
  Tej Stack does (`tej/SKILL.md:35`).
- Five reference files are shared byte-identical with tej-core spotlight (`scripts/validate.py:132-145`).
