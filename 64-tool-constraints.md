# Tool 64: tool constraints agents repeatedly hit

Severity: medium. Read 00-README.md first for the matching loop and what gets delivered.

State: written 2026-12-12. These are app/tool facts, not game facts.

## Compiler dumps

- The phase-capture tool is unsupported for this compiler: it reports that phase capture supports native GCC
  drivers only. Do not retry it per function.
- The compiler-source tool works and can read the allocator sources; on one allocator tie it explained the priority
  formula and the tie-break by pseudo creation order.
- Local compiler builds outside the app can emit RTL dumps with the appropriate flag. These were used to confirm
  allocation priorities and reload phases. A dump whose printed call target is wrong for a forward branch should not
  be trusted; decode the Thumb branch by hand.

## Inline assembly pins

An empty `asm("")` pin, or any inline assembly, is rejected by the judge: "inline assembly is not allowed; matches
must come from C". The fake-match last resort is unavailable in this app. Do not submit such a candidate; restore
the saved best and record the rejection.

Issue #317 asks n-delic's app for an exception: inline asm in a function a person writes by hand, marked by the user,
for code no C makes (a Visual C++ 6.0 game's `cpuid` probe). Agents would still be refused. The rule is `_CHEAT` in
`app/forkengine.py`.

## Boundary actions

`propose_change` trim/split, `suggest_boundary`, `get_boundary_evidence` and join-previous are MIPS-only. On a
Thumb project they are refused with a message about needing an extent adapter. The workaround is a note plus a
user-performed data edit (briefs 60 and 62).

## Misleading linker diagnostics

A call-target warning is often a placement artifact, not evidence of a wrong callee. One function matched 96/96 with
38 diff rows, mostly register allocation: both ROM calls decoded to the same callee from raw bytes, while the
candidate emitted a warning that it called something else. A call-arity warning also fired on the prototype that
matched the target's argument registers; two further cases confirmed that warnings around shifted instruction
streams are unreliable.

- Decode a suspected wrong call target from raw ROM bytes before changing the callee. A Thumb `bl` is PC-relative;
  the bytes decide, not the warning.
- Do not move a call or change a prototype to silence a diagnostic when the byte diff does not call for it.

## Suggestion guard (exact-match promotion deadlock)

An exact diagnostic trial can be blocked when a function's recorded best score is already zero but its status is
still open: the prepared-candidate guard refuses a score that does not improve on the recorded best. Root cause is
the record guard for prepared bundles, which raises whenever the score is not strictly better than the recorded best;
diagnostic trials update the best score without setting matched status. A local patch also accepted
`matched and score == 0 and status == 'open'`; after restart the suggestion applied and the function matched. An app
update will overwrite the patch.

## Deep-proposal result key race

A reader takes `result['choices']` while the worker writes `result['candidates']` and a callback renames the key.
Under DB-write contention the reader can win the race and fail the whole deep-lane turn. A flagged function's saved
data was intact; the cause was the race. Needs a library fix or a defensive `.get`.

## Repair-family prefix collision

A nested-guard repair used `str.index` to find the second `&&` operand. When that operand is a prefix of the first,
`index` returns zero and the following `rindex` raises. One crashing family aborts the whole proposal batch, so a
deep-permuter produced zero candidates for two functions. Resolved locally by changing `index` to `rindex`, with a
backup of the original. A source-side workaround — swapping the `&&` operands — also works, but the library fix
covers every function with the same shape.

## What to do

- Match the tool to the job: dumps from local builds, allocation reasoning from compiler source, flag screening from
  the app's experiment tools, and user-performed edits for extents.
- Record a constraint once in a note so later agents do not rediscover it on every function.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify these claims, question the
assumptions and challenge or correct them wherever they may be wrong. Tool support changes between releases.
