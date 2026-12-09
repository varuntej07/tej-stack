# Rebuild and prove it

Only when the user asks to rebuild, clone or reimplement behavior.

## 1. Behavior spec first

Write what the original does, from findings, before writing code: inputs, outputs, errors,
limits, formats. Each line points at its findings. This spec, not recovered source, is what the
rebuild is written from. Recovered proprietary code is never copied into the rebuild; a
user's own or permissively licensed code may be reused under its license.

## 2. Obligation ledger

| # | Behavior | Owner (file or function in the rebuild) | Fixtures | Verifier | Status |
|---|---|---|---|---|---|

- One behavior per row, one owner per row.
- Fixtures cover a positive case, a negative case (input the original rejects) and a malformed
  case (truncated, wrong type, oversize).
- The verifier runs the same fixture through the original and the rebuild and compares outputs,
  exit codes and error text. Its authority must match the claim: a byte-level claim needs a byte
  diff, a behavior claim needs the same observable result.

## 3. Closing rows

- A row closes only on a passing verifier run, recorded with the command and its output.
- `skipped`, `truncated`, `timed out` and `unknown` never count as pass.
- The final report lists every row with its status. "Equivalent" is claimed only for the rows
  that passed, never for the whole program.

## 4. Divergences

A difference the user wants (a fix, a cleaner API) is recorded as a design choice, separate from
observed behavior, so a later reader can tell parity from intent.
