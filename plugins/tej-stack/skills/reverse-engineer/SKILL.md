---
name: reverse-engineer
description: Work out how an app, binary, package, web product, protocol or file really works from the artifact itself, label every claim as observed, derived or inferred, and, when asked, rebuild a piece and prove it case by case against the original. Use for requests to reverse engineer, decompile, disassemble or inspect an APK, IPA, Electron or ASAR app, exe, dll, ELF, Mach-O, firmware image, unknown file, HAR, pcap or a web app's private API, to find out how a feature of a product works, what an app sends over the network, what changed between two versions, or to clone or reimplement behavior for interoperability. Works with the command-line tools already on the machine and with REA (Reverse Engineer Anything) MCP tools when connected. Refuses cracking, DRM, license or anti-cheat bypass, and copying proprietary code. A failure in the user's own code goes to trace-failure; a map of the user's own repo goes to tej-core lld.
---

# Reverse Engineer

> **Update check (run silently first):** run `bash "<this skill's directory>/../../bin/check-update.sh"` and read its single `TEJ_STACK:` status line. If it reports `UPGRADE_AVAILABLE`, tell the user once, in one line, that a newer Tej Stack is available and they can upgrade with `claude plugin marketplace update tej-stack; claude plugin update tej-stack@tej-stack` and then `/reload-plugins`, then continue. On `UP_TO_DATE` or `CHECK_SKIPPED`, or if the script is missing or errors, say nothing and continue.

Find out how something works from the thing itself, and say exactly how sure you are of each
part. The method comes first, the tools second: any tool that reads the artifact will do.

Read-only by default. Never modify the target, its accounts or its servers. Build something only
when the user asks for a rebuild.

## 1. Three facts before any tool

1. **The target.** A path, a package id, a URL or a capture file. If the user says only "the
   app", ask which one. Never pick a sample for them.
2. **The question.** What they want to know ("how does sync work", "what does it send", "what
   changed in 2.4"). A target with no question gets one recon pass and a list of questions it
   could answer, nothing deeper.
3. **The basis.** The user owns it, wrote it, has permission, or the purpose is
   interoperability, security research, a CTF or preservation. Ask once only when nothing in the
   request or the target suggests it. Then check the request against
   [authorization.md](references/authorization.md); a refused request ends here with the reason
   and the legitimate alternative.

## 2. Route by target type

Look up the target in [targets.md](references/targets.md) and follow its route. Each route lists
the command-line tools and the REA MCP tool for every step. Before the first step:

- Check which listed tools exist (`command -v`, `Get-Command`) in one call, and whether REA MCP
  tools are connected. Use REA when connected, the CLI route otherwise, and say which.
- A missing tool is a finding, not a blocker: take the next tool in the route, or record "not
  checked: <tool> missing" with its install line.
- No route matches: start from magic bytes, entropy and strings (the "Unknown file" route).

## 3. Read before you run

- **Static first.** Inventory, then structure, then the specific code path the question names.
  Summaries before detail; narrow before you dump.
- **Dynamic only when static cannot answer**, and only on something the user may execute.
  Before the run, write down: what runs, with what input, what you expect, what failure looks
  like, and when you stop. Say whether the user or you performs the action.
- **Quiet output.** Send any command output longer than about 40 lines to a log file
  (`.context/4-scratchpad/runs/<name>.log` when the repo has one, otherwise the temp folder),
  then read only the lines that answer the question. Show the user findings, never raw dumps.

## 4. Label every claim

Follow [evidence.md](references/evidence.md):

- **observed**: seen in the artifact or a capture, with its pointer (offset, sha256, recovered
  file:line, request id).
- **derived**: follows from observed facts by a stated step.
- **inferred**: a reasonable guess; says what would confirm it.
- Absence in a partial search proves nothing: "not found in the 3 bundles searched" is bounded,
  never "does not exist". Static analysis never claims what happened at runtime.
- Every open question goes to the unknowns list with what would close it.

## 5. Rebuild, only when asked

Follow [rebuild.md](references/rebuild.md): one obligation per behavior, fixtures with positive,
negative and malformed cases, and a comparison against the original for each. Write from the
behavior spec, not from recovered proprietary source. An obligation closes only on a passing
comparison; skipped, truncated or unknown never counts as a pass.

## 6. Close out

End every run with the report shape in [evidence.md](references/evidence.md):

1. One plain paragraph: what the target is and the answer to the question.
2. Findings, each with its label and pointer.
3. The closeout table: each question as **answered**, **partial** or **unresolved**; counts of
   observed, derived and inferred findings; every refused step with its reason.
4. Unknowns, each with the next check that would close it.

When the repo has `.context/4-scratchpad/`, also write the report to
`.context/4-scratchpad/re-<target>.md`. Never call a broad investigation complete while a
question is open.

## Hand off instead

| The request is really | Go to |
|---|---|
| A crash or error in the user's own code | `trace-failure` |
| How the user's own repo or flow works | `/tej-core:lld` or `/tej-core:search` |
| A promo video of the user's app | `promo-reel` |

Method inspired by REA, Reverse Engineer Anything (github.com/morluto/rea, MIT); not affiliated.
