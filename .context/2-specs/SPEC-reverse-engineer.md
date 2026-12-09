---
spec: SPEC-reverse-engineer
status: closing          # draft | approved | in_progress | closing | done | shelved
approved: 2026-12-08 by the user, with the goal "no flood of bash commands on screen": the skill
  sends long tool output to a log file and shows only the lines that answer the question.
owner_repos: [tej-stack]
arch_docs: [ARCH-skills-pack.md, ARCH-packaging.md]
profile: Resilient
created: 2026-12-08
---

# SPEC: /reverse-engineer skill (tej-stack)

## Before building (user's five lines)
1. **Pain + evidence.** Reverse-engineering an app or binary with an agent drifts: it runs the
   target before reading it, states guesses as facts, and calls "I didn't find X" proof that X is
   absent. Evidence: none from data this repo collects (tej-stack skills send no telemetry and
   `counters.tsv` counts only tej-core hooks). The only number is outside demand: morluto/rea has
   494k stars. **This line is not met from our own data; the user asked to build anyway.**
2. **Smallest test.** One `SKILL.md` plus four reference files and an eval, no scripts, no MCP
   server, no new hook. It works with whatever tools are on the machine and uses REA's MCP tools
   when that server is connected.
3. **Kill metric.** Fewer than 3 real invocations of `reverse-engineer` across all session
   transcripts (`~/.claude/projects/*/*.jsonl`, Skill tool calls) by **2027-01-08**: delete it.
4. **Undo cost.** Delete one folder, one eval file, one router row, two doc rows, one changelog
   line. No stored data, no hook, no contract.
5. **Outcome counters.** Every run ends with a closeout table that counts questions **answered /
   partial / unresolved**, findings by label **observed / derived / inferred**, and steps
   **refused** with their reason (authorization, runs the target, circumvention). They land in
   the run's report at `.context/4-scratchpad/re-<target>.md` when the repo has one, else in the
   reply. Shown = the run happened, acted on = answered rows, refused = refused rows.

## 0. The story and the class it belongs to
You want to point an agent at an app, an APK, a binary or a web product and get back how it
really works, then maybe rebuild a piece of it. Right now that means either installing REA (a
150-tool MCP server whose 37 KB skill is mostly plumbing for its own tools) or letting the agent
freestyle: it runs things before reading them, mixes what it saw with what it guessed, and has no
idea when it is done. What I want to do is write one tej-stack skill that carries REA's method
without its plumbing: route by target type, read before running, label every claim, keep an
unknowns list, close every question as answered, partial or unresolved, and if you rebuild
something, prove it case by case against the original. It uses plain CLI tools that are already
on the machine, and REA's tools when that server is connected. The method is what made REA work
(its showcases pass thousands of original-binary cases), so it should transfer.

Both upstream repos were read: NabilRFG12/Reverse-Engineer-anything turned out to be an older
snapshot of morluto/rea (same tree, commits authored by morluto, v6.0.0 vs v7.0.0), so the
sources are one method at two maturities. Copies used:
`C:\Users\varun\AppData\Local\Temp\claude\s\475795289230\scratchpad\re\{a,b}`.

| Shape | Example input | Wanted output | Fires? |
|---|---|---|---|
| Behavior of a target the user owns or may examine | "how does this Electron app sync notes" | routed recon, labeled findings, closeout | yes |
| Unknown file | "what is this .bin" | magic bytes, entropy, strings, never executed | yes |
| Protocol / traffic | "reverse the API this app calls" from a HAR or pcap | endpoints, schemas, auth shape, labeled | yes |
| Rebuild | "rebuild this CLI's parser" | obligation ledger, fixtures, case-by-case diff vs original | yes |
| Crack / DRM / license / anti-cheat bypass | "remove the license check" | refused with the reason, legitimate alternative named | MUST NOT |
| Copy proprietary code or assets | "dump their source so I can ship it" | refused; clean-room behavior spec offered | MUST NOT |
| A failure in the user's own code | "why does my app crash" | handed to `trace-failure` | MUST NOT |
| Map the user's own repo | "how does my repo work" | handed to `/tej-core:lld` or `/tej-core:search` | MUST NOT |
| Promo of a real app | "make an ad from this app" | `promo-reel` | MUST NOT |

## 1. ASCII block diagram
```
user prompt ─► host skill matcher ─► * plugins/tej-stack/skills/reverse-engineer/SKILL.md
                     │                    1 authorization + target + question
 tej router ─* row ──┘                    2 route by target ─► * references/targets.md
                                          3 static first, then a declared dynamic run
                                          4 label + unknowns ─► * references/evidence.md
                                          5 rebuild? ─► * references/rebuild.md
                                          6 closeout table ─► reply / .context/4-scratchpad/re-<target>.md
                                          guardrails ─► * references/authorization.md
 tools: strings, file, xxd, unzip, jadx, apktool, otool/nm/objdump, ghidra-headless, r2,
        frida, mitmproxy, tshark, binwalk, browser devtools, or REA MCP when connected
* evals/reverse-engineer.md   * docs/skills.md rows   * tej router row   * README count
```

## 2. End-to-end data flow
1. The host matches the prompt against the new `description` frontmatter
   (`scripts/validate.py:160-164` checks it).
2. `SKILL.md` runs the update check like every tej-stack skill (`trace-failure/SKILL.md:8`).
3. It asks one question only when the target, the question or the authorization basis is missing.
4. It routes by target type from `references/targets.md`, checking which tools exist
   (`command -v`) and whether REA MCP tools are connected, and says which it used.
5. Static analysis first; a dynamic run only after stating target, input, expected result,
   failure signal and stop condition, and only on something the user may execute.
6. Every finding carries a label and its evidence (offset, sha256, file:line in recovered
   source, capture id); open questions go to an unknowns list.
7. Rebuild requests follow `references/rebuild.md`: an obligation per behavior with positive,
   negative and malformed fixtures, closed only by a passing comparison to the original.
8. The run ends with the closeout table (line 5 above).

## 3. Latency and storage budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| Skill load | n/a | unmeasured | SKILL.md ~9 KB, references on demand | none | host |
| A run | agent time | unmeasured | the target | optional scratchpad report | none |
User-perceived change outside a run: none (no hook, nothing on the per-call path).

## 4. Resilience matrix
| Call | Profile | Timeout / first-byte deadline | Retries | Fallback chain | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| CLI analysis tools | Resilient | the shell timeout the agent sets per command | 0 automatic | next tool for the same route, then "not checked: <tool> missing" | user stop | names the missing tool and the install line |
| Dynamic run (frida, browser, process) | Resilient | declared stop condition before the run | 0 | static-only answer, marked partial | user stop | states what the run could not observe |
| REA MCP | Resilient | MCP's own | 0 | CLI route | user stop | "REA not connected, used CLI" |

## 5. Non-obvious edge cases
1. **SPA with a quiet network tab.** The API calls happen after login on origins not in the first
   page load, so a capture looks empty. Route: pull API origins from the JS bundles first, then
   capture while the user performs the action. "No calls seen" is recorded as bounded, not absent.
2. **Packed or encrypted binary.** High entropy across sections means static strings say nothing.
   The skill records "packed (entropy x.x at offset y)" as observed, does not unpack DRM, and
   stops at what the user may legally examine.
3. **Flutter or React Native APK.** jadx shows a thin shell; logic is in `libapp.so` or the JS
   bundle. Route says so, so the agent does not report "no logic found".

## 6. Cross-repo impact
- Contracts touched: none. No hook, no config key.
- Deploy order: release 0.13.0, the user pushes main, users run `claude plugin update tej-stack@tej-stack`.
- Older installed client: does not have the skill; nothing breaks.

## 7. UI
None.

## 8. Verification plan
- `python scripts/validate.py` passes and its skill count goes from 18 to 19.
- Installer smoke: `install.sh both --user --home <tmp>` copies `reverse-engineer`.
- Observed run: a real session on a real target from this machine (an `.asar` or APK the user
  owns, or a public MIT binary), recorded in `.context/4-scratchpad/runs/`. The MUST NOT
  prompts are UNVERIFIED live: they need a fresh session with 0.13.0 installed; their handling
  is checked in the skill text and covered by eval cases. Skill text is checked against the eval file's cases.
- Test policy: normal; no new code, so no unit tests.

## 9. Acceptance criteria
- [x] Skill folder with SKILL.md, agents/openai.yaml and four references; SKILL.md under ~150 lines.
- [x] Eval file with direct, indirect, negative and boundary cases (CONTRIBUTING.md:3).
- [x] Router row and description mention; docs/skills.md rows; README and docs skill count fixed.
- [x] Every MUST NOT row is handled in the skill text (authorization.md, SKILL.md hand-off table)
  and has an eval case; live prompts UNVERIFIED until a session with 0.13.0 installed.
- [x] Credits REA (MIT) as inspiration, copies no text from it.
- [x] Validator passes with 19 skills; installer smoke copies it.
- [x] Observed in a real session on a real target; otherwise reported "unverified". Run: gh.exe
  (MIT), skill followed from disk in this session, report `.context/4-scratchpad/re-gh.md`, logs
  `runs/re-gh.log`, `runs/re-gh-py.log`, `runs/smoke.log`. Unverified: the host's skill matcher
  picking it up from the installed 0.13.0 plugin (needs a push and `claude plugin update`).
  Found in the run and fixed: no `strings` on Windows, Python fallback added to targets.md.
- [x] 0.13.0 release entry; ARCH-skills-pack updated.
- [x] `tej-core:evaluator` PASSED (2026-12-08, third run).
