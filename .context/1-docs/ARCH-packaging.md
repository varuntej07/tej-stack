# ARCH: packaging, validation and release

Scope: the version, changelog, five plugin manifests, two marketplaces, the validator, the
installers and CI. Resilience profile: **Resilient**. Sources: live code read on 2026-12-08.

## 1. ASCII Block Diagram
```
VERSION ──┬─► CHANGELOG.md newest "## x.y.z"
          ├─► plugins/{tej-stack,tej-core}/.{claude,codex}-plugin/plugin.json, plugins/speed-dial/.claude-plugin/plugin.json
          └─► scripts/validate.py ◄── .github/workflows/validate.yml (ubuntu + windows)
.claude-plugin/marketplace.json (tej-stack, tej-core, speed-dial)
.agents/plugins/marketplace.json (Codex: tej-stack, tej-core)
scripts/install.sh | install.ps1 ─► copies plugins/tej-stack/skills/* to ~/.claude/skills or ~/.codex/skills
```

## 2. End-to-End User Data Flow
1. `validate.py:validate_plugin` checks semver (`:42-44`), CHANGELOG head equals VERSION
   (`:46-51`), tej-stack manifests (`:53-65`), marketplaces (`:67-92`), and every extra plugin's
   manifest, skills path and hook file targets (`:95-128`).
2. `validate_skills` checks folder names, frontmatter, placeholders, links, `agents/openai.yaml`
   and eval files (`:148-184`), for tej-stack and each extra plugin with skills (`:189-193`).
3. `validate_shared_references` keeps spotlight and get-cited references byte-identical (`:132-145`).
4. CI runs the validator and both installer smoke tests on push and PR (`.github/workflows/validate.yml`).
5. Users install with `claude plugin install <plugin>@tej-stack` and update with
   `claude plugin marketplace update tej-stack; claude plugin update <plugin>@tej-stack`.

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| validate.py | seconds | unmeasured | repo files | none | none |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| validate.py | Resilient | none needed (local) | 0 | none | Ctrl-C | `ERROR: <reason>` exit 1 (`:15-17`) |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- Every shipped change is a release: VERSION, CHANGELOG head and all manifests agree.
- Installer changes are tested on PowerShell and a POSIX shell (AGENTS.md).
- The skill count printed by the validator is the real count; check it moves when a skill is added.
