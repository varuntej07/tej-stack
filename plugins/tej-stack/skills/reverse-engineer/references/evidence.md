# Evidence, unknowns and the report

## Labels

| Label | Means | Must carry |
|---|---|---|
| observed | Seen directly in the artifact or a capture | A pointer: file offset, sha256, recovered file:line, function address, request id or capture line |
| derived | Follows from observed facts by a step you can state | The facts it rests on and the step |
| inferred | A reasonable guess | Why it is plausible and the check that would confirm or kill it |

Rules:
- Static analysis shows what code could do, never what it did. "Calls `upload()`" is observed in
  code; "uploads on launch" needs a run.
- A search covers what it covered. Write the boundary: "not found in `out/sources` (2,140 files)
  or the 3 JS bundles" is a finding; "does not exist" is not.
- Matching a static function to a runtime event is a hypothesis until an explicit mapping
  (address, symbol, stack) ties them.
- Never paste secrets, tokens or personal data found in the artifact. Name the field and where
  it lives.

## Unknowns list

One row per open question, kept current through the run:

| # | Question | Evidence for | Evidence against | Next check |
|---|---|---|---|---|

A row leaves the list only when the next check ran and its result is recorded as a finding.

## Report shape

```text
<Target> (sha256 <first 12>, <type>), question: <question>.
<One plain paragraph answering the question, with the confidence in words.>

Findings
  [observed]  <claim>. <pointer>
  [derived]   <claim>. From <findings>, because <step>.
  [inferred]  <claim>. Confirm with <check>.

Closeout
  | Question | Status | Rests on |
  |---|---|---|
  | <q1> | answered | F1, F3 |
  | <q2> | partial | F4; runtime not observed |
  | <q3> | unresolved | U2 |
  Findings: <n> observed, <n> derived, <n> inferred.
  Refused: <step> (<reason>), or "none".
  Tools: <REA | CLI: list>; not checked: <tool missing>.

Unknowns
  U1 <question>. Next: <check>.
```

The closeout counts are the skill's outcome counters: shown (a run happened), acted on
(answered rows), refused (refused rows, by reason).
