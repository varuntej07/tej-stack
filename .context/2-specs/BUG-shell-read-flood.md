---
spec: BUG-shell-read-flood
status: closing          # user said "just do what I wanted", 2026-12-08: approval given
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-hooks.md]
profile: FastFail
created: 2026-12-08
---

# BUG: sessions read code through chained shell commands and flood the screen

## Symptom and evidence
The user's screen fills with `cd X && grep ... | head; echo ---; sed -n ...; cat ...` blocks
while Claude works. Counted with `bash_reads.py` over the 25 newest aura-desktop transcripts
(`~/.claude/projects/C--Users-varun-mobileapps-aura-desktop/`), on 2026-12-08:

| Sessions | Shell calls | Read-only shell calls | Chained | Read/Grep/Glob | Reads via shell |
|---|---|---|---|---|---|
| Pasted session 3a552157 | 109 | 79 | 78 | 2 | 98% |
| Pre-0.12 (18) | 1085 | 805 | 770 | 131 | 86% |
| 0.12.x (6) | 315 | 211 | 205 | 99 | 68% |

Not a 0.12 regression: it was there before. Root cause: Claude Code's auto-mode system prompt
tells the model it may read files with `cat`, `head`, `sed -n` and search with `grep` and `find`
through Bash, and nothing in tej-core (`plugins/tej-core/rules/core.md`, before or after 0.12)
says otherwise. A prose rule competes with that prompt; a hook does not.

## Taxonomy
| Shape | Example | Wanted | Fires? |
|---|---|---|---|
| Chained reads | `cd src && grep -n x a.rs \| head -40; echo ---; sed -n 1,80p b.ts` | denied, told to use Read/Grep/Glob | yes |
| Single read | `cat src/App.tsx` | denied | yes |
| Search | `grep -rn foo src`, `find . -name '*.rs'`, `rg foo` | denied | yes |
| PowerShell read | `Get-Content a.ts`, `Select-String foo *.ts` | denied | yes |
| Build or test piped | `cargo test 2>&1 \| tail -20` | runs | MUST NOT |
| git with pager tool | `git log --oneline \| head -5`, `git diff \| grep x` | runs | MUST NOT |
| Output to a log | `grep -rn foo src > runs/x.log` | runs (the quiet pattern) | MUST NOT |
| Edit in place | `sed -i 's/a/b/' f` | runs | MUST NOT |
| Analysis pipeline over a tool | `gh run list \| head`, `python x.py \| tail` | runs | MUST NOT |
| A word inside a string | `echo "use grep"`, `git commit -m "cat"` | runs | MUST NOT |
| Edit in place, any flag order | `sed -E -i`, `sed -n 1p f -i`, `sed -i.bak`, `awk -i inplace` | runs | MUST NOT |
| find that deletes or runs | `find . -name '*.pyc' -delete`, `find . -exec rm {} +` | runs | MUST NOT |
| Aggregation (Read and Grep cannot count) | `awk -F'\t' '{print $3,$4,$5}' ~/.claude/tej-core/counters.tsv \| sort \| uniq -c`, `wc -l log` | runs | MUST NOT |
| Bash `type`/`dir` (command lookup) | `type python`, `type -a node` | runs | MUST NOT |
| PowerShell provider listing | `gci env:`, `Get-ChildItem Env:PATH` | runs | MUST NOT |
| File metadata | `stat dist/app.js` | runs | MUST NOT |
| PowerShell `type` on a file | `type file.txt` (PowerShell tool) | denied | yes |

Known gaps, accepted (counted by the kill metric): `\grep`, `command grep`, `env grep`,
`LC_ALL=C grep`, `/usr/bin/grep`, `sudo cat`, reads inside `{ }`, `if`, `for` or `$( )`, and
any command with a sort, uniq or wc segment (`head -1 data.csv; wc -l data.csv`, a chained read
ending in `| wc -l`), which runs so that aggregation, such as the counters command, keeps working.

## Fix
1. `plugins/tej-core/scripts/outward.sh` (already one awk process per shell call): split the
   command on `;`, `&&`, `||`, `|` and newlines; when every segment starts with a read word
   (`cat head tail sed grep egrep fgrep rg awk find ls nl tree less more Get-Content gc
   Select-String sls Get-ChildItem gci`, plus `type` and `dir` on the PowerShell tool only) or a
   neutral word (`cd echo printf cut tr Set-Location Write-Output`), at least one is a read
   word, no segment aggregates (`sort uniq wc`), edits in place, runs a `find` action or lists a
   PowerShell provider path, and nothing is redirected to a file, return `permissionDecision: deny` with the reason naming Read, Grep and
   Glob. Counted `shell_read denied <first word>`. Every mode, since a deny never prompts.
2. `plugins/tej-core/rules/core.md`: one line in How to work so the model uses the right tools
   first instead of learning from denials.
3. Eval case in `evals/tej-core/feature.md`; README and ARCH-tej-core-hooks updated; CHANGELOG.

## Verification
- Smoke: every taxonomy row piped through `outward.sh pre` as hook JSON, recorded in
  `runs/shell-read-guard.log`.
- Observed: a headless `claude -p` session in aura-desktop with `--plugin-dir plugins/tej-core`,
  then `bash_reads.py` on its transcript. Target: read-only shell calls at or near 0, reads done
  with Read/Grep/Glob.
- Kill metric: if a week of real sessions (by 2026-12-15) still shows over 10% of reads via the
  shell, or users report a legitimate command denied, revisit the word list.

## Acceptance criteria
- [x] Every "yes" row denied, every MUST NOT row runs, recorded.
- [x] Observed in a real headless session with the plugin loaded.
- [x] core.md, eval, README, ARCH doc, CHANGELOG updated.
- [x] `tej-core:evaluator` PASSED (2026-12-09, fourth run).
