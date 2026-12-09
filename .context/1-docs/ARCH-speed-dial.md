# ARCH: speed-dial

Scope: a UserPromptSubmit hook that maps a short prompt to a saved command with Jev (TypeSafe)
and runs it in a new terminal, blocking the prompt so the model never starts. Resilience
profile: **FastFail**. Sources: live code read on 2026-12-08; paths relative to `plugins/speed-dial/`.

## 1. ASCII Block Diagram
```
prompt ─► hooks/hooks.json (UserPromptSubmit, 3 s) ─► scripts/speed-dial.mjs main()
            ├─ "speed-dial trust" ─► trust(projectFile) (hash recorded)
            ├─ entries: ~/.claude/speed-dial.json + trusted <repo>/.claude/speed-dial.json
            ├─ gates: key set, 1..12 words, not / or ! ─► else pass through
            ├─ decide() ─HTTPS 1.5 s─► Jev (ids + descriptions only)
            └─ both confidences >= 0.85 ─► launch() new terminal ─► block(reason)
```

## 2. End-to-End User Data Flow
1. `main` (`scripts/speed-dial.mjs:45`) reads the hook JSON; the trust prompt short-circuits (`:52-54`).
2. User entries load first, project entries only when the file's sha256 is trusted (`:60-76`).
3. Pass-through on no key, no entries, 0 or more than 12 words, or a `/` or `!` prompt (`:83-87`).
4. `decide` asks Jev with a 1.5 s abort (`:205-253`, `:24-26`); both `intent` and `task`
   confidences must clear 0.85 (`:93-95`).
5. Once matched, failures are loud: missing command or folder blocks with the reason (`:100-108`);
   `launch` opens a terminal per platform (`:255-311`).

## 3. Latency & DB/Storage Read-Write Budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| Jev decision | 1500 cap | ~150 warm (`:24-26` comment) | entries | `~/.claude/speed-dial/state.json` | trust hashes |

## 4. Resilience Profile
| Call | Profile | Timeout | Retries | Fallback | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| Jev fetch | FastFail | 1500 ms | 0 | pass through to Claude | AbortController | none (fail-open by contract, `:11-15`) |

## 5. Non-Negotiable Invariants, Micro-Rules & Must-Not-Fire Edge Cases
- Fail open: every error path exits 0 with nothing on stdout (`:11-15`, `:43`).
- Jev sees ids and descriptions, never commands (`:9-10`).
- MUST NOT: an untrusted project file's entries never run; the notice shows once per file version (`:66-75`).
