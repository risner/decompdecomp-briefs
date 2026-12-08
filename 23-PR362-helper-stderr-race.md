# Fix 23: a helper's stderr is read after its exit is handled

Severity: low (a flaky test, but also a real retry instead of a stop). Read 00-README.md first for setup, tests and
the deliverable. Line numbers are at `906f7bc` (main on 2026-12-02).

## The problem

- `src/decompnet/app/agents.py`, `Manager._run_cli`: `drain_err` (:1350-1356) reads the helper's stderr into
  `errors` on its own thread, started at :1358 and never joined.
- After `code = proc.wait()` (:1377), `everything` is built from `errors` straight away. The sign-in check
  (`_SIGNED_OUT.search(everything)`, :1395) and the limit, credit, throttle and auth checks all read it.
- When a helper prints why it stopped on stderr and exits at once (omp's `No default model selected. Use /login,
  ...`), the thread may not have stored the line yet. The check misses it, and the helper is retried as an ordinary
  failure instead of stopping with "isn't signed in".
- Seen on macOS in a full run (2261 passed, 1 failed, under load):
  `tests/test_agents.py::test_an_omp_nobody_signed_in_to_stops_and_says_so[stderr]`, `s.signed_out` False
  (tests/test_agents.py:381). It passes on its own and in lighter runs.

## What a fix should do

- Keep the reader thread, and join it after `proc.wait()` (once the stop check has returned) before `everything` is
  built.
- Cap the wait (5 s). A process the helper started and left running can hold stderr open, and the join must not hang
  the runner.

## The fix

`~/tmp/pr357/fix-helper-stderr-race.diff`, with PR text in `~/tmp/pr357/PR-helper-stderr-race.md`. It applies on
906f7bc. `tests/test_agents.py` gives 80 passed, and ruff is clean. Branch: `fix/helper-stderr-race`, its own PR from
main (not part of #357).

## Tests

The existing parametrized test covers it; with the join it no longer depends on timing. To prove the race in a
test, make the child print to stderr and exit while a patched `k.clean_stderr` sleeps briefly. The check must still
see the line.
