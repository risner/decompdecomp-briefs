# Fix 59: a project's database grows to 13 GB, and the Deep permuter stalls on it

Severity: medium (one report so far; the cause below is a measured lead, not confirmed on the reporter's database).
Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd` (1.0.11-alpha.3,
main on 2026-12-10). The research behind this brief was shallow: expect errors, and correct them.

## The report

On decompdecomp's Discord (2026-12-09), a user working on a GBA game (ROM mode, about 4,800 functions, the reporter's
own public decomp repository; ask the user for the link, and don't name the game in anything delivered):

- frequent crashes or hangs; a single Deep permuter pass never finishes;
- no clear cause in what they saw, but they put it down to "bottlenecks with the project sqlite database";
- that database is 13 GB, for one project.

Not known yet: the decompdecomp version, the operating system, whether it's a crash (the app quits) or a hang (it
stops responding), and what the log says. The user's own 30,000-function PC project has not shown it.

## Where things are

- The database is one file for every project: `<home>/.decomp/decomp.db` (`app/cli.py:169`, `:227`), next to the
  log, `<home>/.decomp/logs/decomp.log` (:171). So "13 GB for one project" may be the whole file.
- `src/decompnet/store.py`: the schema (`SCHEMA` :12-93), `Store` (:262): WAL mode, `journal_size_limit` 64 MB
  (`WAL_SIZE_LIMIT_BYTES` :255), one writing connection behind one lock (`tx` :358), a reading connection per thread.
- Three tables grow with every bit of work and nothing ever deletes from them (no `DELETE FROM attempts`,
  `context_versions` or `events`, and no `VACUUM`, anywhere in `src/`):
  - `attempts`: every compile's whole C source (`network.py` `_record` :1349, the insert at :1356);
  - `context_versions`: **a whole copy of the header for every edit** (`network.py:1413` and `:1450` (renames),
    `app/engine/editing.py:293`, `app/engine/rooms.py:152` and `:283`, `app/forkengine.py:823`). A ROM project's
    header holds every type and prototype the game has, so it can be hundreds of KB to MBs; each edit by any agent
    adds another copy;
  - `events` (`network.py:577` `_event`): small rows, but many.

## The lead: reading the header reads every old version of it

`network.py:535` `_context` picks the header a function compiles against:

```sql
SELECT * FROM context_versions WHERE project_id=? AND unit IN (?, '') ORDER BY unit=? DESC, version DESC LIMIT 1
```

The primary key is `(project_id, version)` and there's no index with `unit`, so SQLite reads every version of the
project's header (each one's whole text, through its overflow pages) to sort them and keep one. The cost grows with
the number of versions times the header's size: the size of the table.

Measured here (Linux, the `Store` from `19328fd`, a 512 KB header, the query above run warm 5 times):

| Header versions | Database | One `_context` |
|---|---|---|
| 1 | 0 MB | 0.7 ms |
| 100 | 53 MB | 17 ms |
| 500 | 263 MB | 103 ms |
| 1,000 | 525 MB | 214 ms |

At 13 GB that's on the order of 5 s a call with everything in memory, and much worse when the file doesn't fit in
the page cache. The Deep permuter calls it about three times per variant:

- `app/deep_permuter.py:152` `_score` calls `input_scope` (:108, which calls `_context` at :115) before the compile
  (:159) and again after it (:175);
- `Permuter._score` (`app/permute.py:376`) calls `_context` again (:382) for the compile itself;
- `input_scope` also hashes the header's whole text each time (:121-126), and `_renew` (:90) writes to `claims` for
  every variant (brief 21 / PR #357 changes `_renew`; check where that PR stands before touching it).

Everything else that compiles in ROM mode (agents' `compile_and_diff`, the automatic permuter, autopilot, drafts)
goes through `_context` too: there are 63 calls in `src/`. So the whole app slows down, not just the Deep permuter.

## Before you start

1. Check every claim here (00-README.md). Re-run the measurement above on today's `upstream/main` (a script that
   makes a `Store`, a project, N header versions of a given size, and times `_context`; keep it in the work
   directory). Also time it with the file bigger than the free memory, or after purging the page cache.
2. **Find out what's in the reporter's 13 GB.** Ask the user to get these from the reporter, run with the app
   closed (`-readonly` writes nothing). Any `sqlite3` build has what they use:

   ```text
   sqlite3 -readonly decomp.db "SELECT 'attempts', COUNT(*), SUM(LENGTH(source)) FROM attempts UNION ALL SELECT 'context_versions', COUNT(*), SUM(LENGTH(header)) FROM context_versions UNION ALL SELECT 'events', COUNT(*), SUM(LENGTH(detail)) FROM events UNION ALL SELECT 'functions', COUNT(*), SUM(LENGTH(target) + LENGTH(asm) + COALESCE(LENGTH(best_source), 0) + COALESCE(LENGTH(matched_source), 0)) FROM functions"
   sqlite3 -readonly decomp.db "SELECT project_id, unit, COUNT(*), MAX(LENGTH(header)) FROM context_versions GROUP BY project_id, unit ORDER BY 3 DESC LIMIT 10"
   sqlite3 -readonly decomp.db "PRAGMA page_count; PRAGMA freelist_count; PRAGMA page_size"
   ```

   Also ask for: the version, the operating system, crash or hang, `decomp.log` around a failed Deep permuter
   pass, and the size of `decomp.db-wal` while it runs. Ask the user to run the same queries on their own
   30,000-function PC database, as a comparison.
3. **Gate.** If `context_versions` is most of the 13 GB, the lead holds: go on below. If it's `attempts` or
   something else, or the log shows another cause (a crash with a traceback, `database is locked`, memory), stop and
   report what the numbers show before changing anything.

## What a fix does (if the gate holds)

- **`_context` reads one row.** An index on `context_versions(project_id, unit, version)` (added in `Store.__init__`
  like the others, with a comment saying why and the measured times), and `_context` looks up the unit's latest
  version, then the project-wide one only if the unit has none: two indexed lookups, whatever the table's size. Same
  result as today's query in every case (a unit with its own header, one without, no header at all). Check the other
  queries on `context_versions` (`_unit_contexts` :543, `_latest_version` :1462, `_next_version` :1467, the export
  and progress code) with `EXPLAIN QUERY PLAN` and fix any that scan the table the same way.
- **The Deep permuter reads the header once per variant, not three times.** No code updates a header row in place
  (`UPDATE context_versions` appears nowhere in `src/`; check), so `(project_id, unit, version)` names the header's
  text: `input_scope` can use the version instead of hashing the text. Keep its purpose: a header edit during the
  search must still stop it (:137, :160, :175).
- **Not in this PR** (say so in `PR.md`'s "Not in this PR", as questions for review): pruning old header versions,
  old attempts' sources or old events, and reclaiming the space (`VACUUM`, or `auto_vacuum`). The history may be
  used (rooms, the export, a function's past tries in the GUI), so deleting it is the maintainer's call. Measure how
  big each table is on the databases you have, and give the numbers.

## Tests

- A `Store` with many header versions, for a project-wide header and for unit headers: `_context` returns the same
  row as the old query for a unit with its own header, a unit without one, and a project with none.
- `EXPLAIN QUERY PLAN` for `_context`'s queries uses the new index (no `SCAN context_versions`, no temporary B-tree).
- The Deep permuter still stops when the header changes during a search (the existing tests in
  `tests/test_deep_permuter.py`; add one if none covers it).
- A timing check is not a test (it's flaky under load): put the before/after numbers in `PR.md` instead, at 1,000
  versions and at the reporter's size if the gate gave it.
