# In-flight audit

What is shipped, committed, pushed but undeployed, and open, across every repo in scope.
`/tej-core:compound` keeps this current; `/tej-core:release` reads it before any deploy. Mark a
claim **VERIFY** when git history alone cannot confirm it.

## 1. Shipped
| Work | Commit(s) | Date |
|---|---|---|
| 0.12.1 outward asks quiet in auto, Stop hook skips untouched specs | b3b3d36 | 2026-12-08 |

## 2. Committed or pushed, not deployed
| Work | Commit(s) | Deploy target |
|---|---|---|
| 0.16.0 evaluator check 12, checks did real work (SPEC-checks-did-real-work) | branch `evaluator-checks-did-real-work`, PR **VERIFY** | marketplace release on merge |

## 3. Uncommitted
| Work | Files |
|---|---|
| 0.12.2 revert of the model-tier coaching split; ordered feature and bugfix steps for every model | `plugins/tej-core/rules/core.md`, `skills/{feature,bugfix}/SKILL.md`, `scripts/{orient.sh,meter.py}`, coaching files deleted, evals, README, CHANGELOG, VERSION, manifests |
| tej-core init of this repo | `CLAUDE.md`, `.claude/rules/*`, `.context/*`, `.gitignore` |

## 4. Open
| Item | Since | Notes |
|---|---|---|
| `fastfail_path_regex` is documented as unused since 0.12.0 (`plugins/tej-core/scripts/config.sh:7`) but init still asks for it | 2026-12-08 | doc drift, harmless |
