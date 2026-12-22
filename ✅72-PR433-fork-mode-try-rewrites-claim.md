# Fix 72: a try in a project writes its claim's hold only when it's half over

Severity: high. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0`
(upstream/main on 2026-12-15, with #398, #399 and #401 merged). This is split out of brief 21 (draft PR #357): it is
the one piece of #357's database work that #398 (brief 63) didn't take. Branch: `perf/fork-mode-claim-writes`.

**Status: done.** PR #433 was approved by n-delic and merged on 2026-12-22 as `b6546d0`. The review's notes are in PR
#439. Brief 88 waited for this and can start. The rest of this brief is as it stood before the merge.

## Why

Brief 21: users saw their SSDs wear down, because a Deep permuter search compiles every variant it tries and writes to
the disk each time. Brief 63 / PR #398 took the two database costs that didn't need the RAM disk: `_context` reads one
row, and the Deep permuter's `_renew` (`app/deep_permuter.py:92-110`) reads the claim first and writes its hold only
when it's more than `RENEW_SLACK` (60 s) short of the deadline (about once per search). `store.SYNCHRONOUS = "NORMAL"`
is on main too.

In PROJECT (fork) mode the same per-try write is still there: `ForkEngine._attempt` rewrites the claim's `expires_at`
on every try, and with a shorter hold than a Deep permuter search asked for. #357's third commit (`58f7bbe`) has that
change in `forkengine.py` and its test in `tests/test_forks.py`; this brief lands it by itself, on main.

## The problem (at a7b46a0)

`ForkEngine._attempt` (`src/decompnet/app/forkengine.py:3404-3415`) does this before every try:

```python
with self.net.store.tx() as db:  # claim bookkeeping, as for ROM projects
    self.net._expire_claims(db)
    claim = db.execute("SELECT agent_id FROM claims WHERE function_id=?", (fn["id"],)).fetchone()
    if claim is not None and claim["agent_id"] != agent.id:
        raise NetworkError(f"{fn['name']} is claimed by {self.net._agent_name(claim['agent_id'])}")
    now = time.time()
    if claim is None and fn["status"] != "matched":
        db.execute("INSERT INTO claims VALUES(?,?,?,?)",
                   (fn["id"], agent.id, now, now + self.net.claim_ttl))
    elif claim is not None:
        db.execute("UPDATE claims SET expires_at=? WHERE function_id=?",
                   (now + self.net.claim_ttl, fn["id"]))
```

- Every try in fork mode goes through here, and every permuter variant is a try: `Permuter._score`
  (`app/permute.py:376-381`) calls `net.forks.attempt(..., keep=False, quiet=best)` for each variant. So a permuter or
  Deep permuter search on a PC, Xbox, PS4, GameCube, Wii or DS project runs `UPDATE claims` per variant: a WAL page
  and a commit (a forced sync until #398), millions of them in a long search. (ROM mode's `_score`,
  `permute.py:382-394`, calls `_compile` directly and never reaches `Network.attempt`.)
- It also overwrites the hold with `now + claim_ttl` (30 min, `network.CLAIM_TTL`, `network.py:29`). A Deep permuter
  search holds its function until its search deadline + 120 s (its `_renew`, `deep_permuter.py:92-110`). For a search
  longer than about 30 min, each try cuts the hold to 30 min and the next variant's `_renew` writes the longer hold
  back: two writes a variant instead of one, and in between the search holds the function for only 30 min. If a turn
  runs past that, `_expire_claims` (`network.py:562-571`) deletes the claim (for the machine agents without counting
  an abandon), and the next try has to insert it again.
- ROM mode's `Network.attempt` claim bookkeeping (`network.py:1147-1165`) has the same unconditional `UPDATE`, but
  that runs only for an agent's own `compile_and_diff` call (once per tool call), not per variant: leave it.

## What the PR does

In `ForkEngine._attempt` (`src/decompnet/app/forkengine.py:3404-3415`):

1. Read `expires_at` in the existing claim lookup (`SELECT agent_id, expires_at FROM claims WHERE function_id=?`).
   The check that someone else holds the function is unchanged.
2. Only `UPDATE` when the stored hold has less than half its TTL left:
   `claim["expires_at"] < now + self.net.claim_ttl / 2`. A hold with more than half left is left as it is, so a try
   that doesn't need to write doesn't; a hold near its end is still renewed (half of 30 min is plenty of room).
3. Write `SET expires_at=MAX(expires_at, ?)` so a longer hold, such as a Deep permuter search's, is never shortened.

The same guard goes into `compile_tools._hold` (`src/decompnet/app/compile_tools.py:158-176`), which made the same
unconditional write once per `try_recipes` batch: a batch that runs during a Deep permuter search cut the search's
longer hold back to `claim_ttl`, and the search wrote it again on its next variant. Its test goes in
`tests/test_compile_tools.py` on the `rig` fixture (no tools needed). (Added during the work: the brief first said to
leave this site.)

Get the `forkengine.py` hunk and its test from #357's branch rather than retyping them:

```text
git show 58f7bbe -- src/decompnet/app/forkengine.py tests/test_forks.py
```

Take those two hunks only from that commit: its `forks/memory.py`, `compiler.py`, templates and WSL/linuxvm changes
are brief 21's other parts and aren't part of this PR. Read the hunks against main's code in case the lines around
them moved.

## Tests

- From #357: `test_a_try_leaves_a_hold_that_is_long_enough_as_it_is` in `tests/test_forks.py`, after
  `test_decomp_wtfs_own_tries_leave_no_claim_behind` (`tests/test_forks.py:172` at `a7b46a0`). It uses the module's
  `fork` fixture (the demo fork project, built with `gcc-2.7.2-kmc` and `objdiff-cli`, `@needs_tools`): run it where
  those tools are installed (`uv run pytest tests/test_forks.py -q`); without them it skips.
  - A hold two hours away is unchanged after a try (`net.forks.attempt(searcher, slug, name, variant, keep=False,
    quiet=0)` with `deep-permuter`'s local agent): it stays at exactly the value inserted. Without the fix it becomes
    `now + claim_ttl` (30 min).
  - A hold 60 s away is extended to almost `claim_ttl` by a try: the renewal still happens.
- Then ruff and the full suite, as 00-README.md says.

## Commit and PR

- Branch `perf/fork-mode-claim-writes` from `upstream/main` (`a7b46a0` or later). Not stacked on #357, doesn't wait
  for brief 21.
- Suggested title: `A try in a project writes its claim only when the hold is half gone` (so the squash-merge subject
  says what changed).
- `PR.md`: say it's split from #357 (brief 21); the rest of #357 (compile folder, WSL `/dev/shm`, project objects in
  memory) stays in 21 for later. No `Co-authored-by:` line: the code is #357's, on the same fork.
- **Not in this PR:** everything else in brief 21; ROM mode's `Network.attempt` claim refresh (`network.py:1165`),
  which is once per agent tool call and not per variant.
