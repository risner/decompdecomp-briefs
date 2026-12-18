# Fix 63: busy projects read the latest header without scanning every old one, and commit without waiting for the disk

Severity: medium. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10). Branch: `perf/fewer-database-reads-and-syncs`. PR #357 (brief 21) will be
stacked on this PR: see "After this PR".

## Status (2026-12-15): done

PR #398 merged on 2026-12-15 (squashed, `e2ac5ff`). Its review had no follow-ups; CI passed but the Intel Mac job
(#399). The rest of this section is as it stood before the merge.


PR #398 is open (fork branch `perf/fewer-database-reads-and-syncs`, `2f20e74`, on `19328fd`, which is still
upstream's main: no rebase needed). Left: the live run (the work folder's `do2.sh`, from "Live run"; it runs on
#397's branch only because the test ROM is a GBA game), then its results in `PR.md` (`gh pr edit 398`). #398 doesn't
wait for briefs 67, 68 or 69.

## Why

Two briefs found database costs that grow with how much a project has been worked on, and that don't need
brief 21's RAM disk to fix:

- **Brief 59** (a ROM project with 1.4 million compiles that locks up; reported on RetroReversing's fork): main's
  `_context` reads every old version of a header to pick the latest, and the Deep permuter calls it about three
  times per variant.
- **Brief 21 / PR #357**: every commit waits for the drive (`synchronous` is SQLite's default, FULL), and the Deep
  permuter's `_renew` commits once per variant.

RetroReversing's fork already fixed the first one: its PR #581 (commit `e580bc4`, by RetroGameDeveloper) reads the
latest header through an index, and measured 200 reads over 5,000 versions going from 0.106 s to 0.0016 s. Credit
it (see "Commit and PR").

For scale: the user's own database has 47 header versions (663 KB) in its largest project, where `_context` costs
about a millisecond either way. The gain is for busy projects: brief 59 measured 214 ms a call at 1,000 versions of
a 512 KB header (a 525 MB table), and growing with the table.

## What the PR does

1. **`_context` reads one row** (`network.py:535-541`). Add an index on `context_versions(project_id, unit,
   version)` in `Store.__init__` (`store.py:298-318`, with the others, and a comment giving the measured times), and
   look up the unit's latest version first, then the project-wide one (`unit=''`) only when the unit has none: two
   indexed lookups. It must return the same row as today's query for a unit with its own header, a unit without
   one, and a project with no header at all. Read Retro's version (their `network.py:966-980` at `6ec9a72`) for the
   shape, but write it in main's style; don't copy their cache (main has no `read_cache`).
2. **The other `context_versions` queries** use the index too, checked with `EXPLAIN QUERY PLAN`: `_unit_contexts`
   (:543), `_latest_version` (:1462), `_next_version` (:1467), and `app/progress.py:1088` (`SELECT DISTINCT unit FROM
   context_versions WHERE project_id=?`), which runs inside `store.tx()`: while it reads the table, every other write
   in the app waits. It should become an index-only scan.
3. **The Deep permuter reads the header once per variant, not three times.** `input_scope`
   (`app/deep_permuter.py:108-126`) hashes the header's whole text, and runs twice per variant (:159, :175). Nothing
   updates a header row in place (`UPDATE context_versions` appears nowhere in `src/`: check), so
   `(project_id, unit, version)` names the text: use the version in the scope and drop the text. A header edit during
   a search must still stop it (:137, :160, :175).
4. **Commits don't wait for the drive: `synchronous=NORMAL`.** From PR #357 as it is: `SYNCHRONOUS = "NORMAL"` in
   `store.py` beside `WAL_SIZE_LIMIT_BYTES`, with its comment, and `PRAGMA synchronous` set in `Store.__init__` after
   `journal_mode=WAL`. With WAL, an app crash keeps every commit; a power cut or system crash can lose the last few,
   never the file. Check whether the reading connections (`_reader`, :376) need it too (they don't write).
5. **The Deep permuter's claim is written about once per search, not per variant.** From PR #357 as it is: `_renew`
   (`app/deep_permuter.py:90`) reads the claim first and writes only when it's more than `RENEW_SLACK` (60 s) short of
   the hold the search wants. Leave out #357's `WorkDirProblem` handling: that's the RAM disk's.

Get #357's parts with `git show` on its branch (`perf/compiles-spare-the-ssd`, head `4c46d18`) for `store.py`,
`app/deep_permuter.py` and their tests; don't retype them.

Not in this PR: anything about the compile folder or RAM disk (brief 21); indexes on `attempts` and pruning old
history (brief 59, after its evidence).

## Tests

- `_context` with many header versions, project-wide and per unit: the same row as the old query in each case above.
- `EXPLAIN QUERY PLAN` for the queries in 1 and 2: no `SCAN context_versions`, no temporary B-tree.
- A Deep permuter search still stops when the header changes during it (`tests/test_deep_permuter.py`; add one if
  none covers it).
- From #357: `PRAGMA synchronous` is NORMAL (1) on the store's connection, and the Deep permuter writes its claim
  once per search (`tests/test_disk_writes.py`, `tests/test_deep_permuter.py` on #357's branch: take those tests).
- No timing test (flaky under load). Put before/after numbers in `PR.md`: `_context` at 1,000 versions of a 512 KB
  header, and on the user's own database.

## Commit and PR

The header lookup follows RetroReversing/decompdecomp#581, so `COMMIT.txt` ends with:
```text
Co-authored-by: RetroGameDeveloper <40120498+RetroGameDeveloper@users.noreply.github.com>
```

`PR.md`'s "What changed" says the `synchronous` and `_renew` changes come from #357, which will be stacked on this PR.

## After this PR

PR #357 is rebased onto `upstream/main` (which has this PR since `e2ac5ff`), and its `SYNCHRONOUS` and `RENEW_SLACK`
hunks drop out (they're here). The user does the rebase; brief 21 says so.
