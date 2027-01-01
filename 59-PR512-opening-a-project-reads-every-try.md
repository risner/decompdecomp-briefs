# Fix 59: opening a project, and its stats, read every try ever made

Severity: medium (one reporter; anyone with a heavily used game meets it). Read 00-README.md first for setup, who runs
what, and the deliverables. Line numbers here are at `6f7a332` (1.0.13-alpha.4, main on 2026-12-30).

This brief began as a report that the app freezes on a heavily used ROM project, on RetroReversing's fork. Checked on
2026-12-31, the freeze didn't reproduce on main, and that fork has since changed the code behind it. What's left for
main is two slow reads.

## The report

From decompdecomp's Discord (2026-12-09 to 12-11): a GBA project with about 4,900 functions and 1.44 million compiles, in a
13.72 GB database, on RetroReversing's fork inside WSL. With the Deep permuter and two agents working, the app stopped
responding. A py-spy record (2026-12-11) showed lookups and compiles queueing on the project's lock behind back-to-back
syncs of the saved folder.

## What's wrong on main

Two requests of the project's page read the row of every try, with its whole C:

- `stats` (`app/engine/gui.py:324`), every 8 s on the overview and agents tabs: its count of compiles per agent.
- `live` (`gui.py:346`), when a project is opened: it reads every try to send the newest 80.

Measured on a made-up project of the reporter's size (4,900 functions, 1.44 million tries, a 1 GB database, all of it in
the file cache): 1.4 s and 1.5 s. The reporter's machine swaps and its file is far bigger, so it should be worse there;
that isn't measured.

## The fix

No new index is needed: `idx_attempts_fn` and `idx_attempts_fn_agent_time` (#476) hold what both need.

- `stats`: count the saved tries from `idx_attempts_fn_agent_time` alone, from the project's functions to their tries
  (`CROSS JOIN`). Count the ones after them, in memory (`Store.keep_try`) or saved meanwhile, in a query of their own.
  One query of both was slower than today's.
- `live`: with no try seen yet, find where the newest 80 begin in `idx_attempts_fn`, and read from there. Later polls
  are already fast and stay as they are.

The answers don't change.

## Tests

- Saved tries, tries in memory and another project's tries are each counted once, where they belong.
- `EXPLAIN QUERY PLAN` shows the count using the covering index.
- Opening a project takes about as many of SQLite's steps with 20,000 more tries. A test with a clock would be flaky.
- The times before and after go in `PR.md`.

## Not in this brief

- **A lookup that doesn't wait behind a sync.** The queue exists on main (`app/progress.py:852`, `app/engine/core.py:76`), but
  a save holds the lock for about 0.1 s. At the reporter's 0.7 syncs a second, skipping the wait gained nothing that
  could be measured; at about 7 saves a second the median lookup went from 241 to 24 ms, and compiles still waited.
  Look at it again if a record from main shows lookups queueing. Lookups must still wait while a pull or a reimport
  is applied: functions are open then until they're judged again.
- **Retro's fork.** Its #6325 (`12a671911`, 2026-12-12), the day after the record, went at the same queue. The reporter
  should update and try again; the work directory has the steps (`59-opening-a-project-reads-every-try.md`).
  Their other freeze, a deep pass at 97% CPU for hours, has no stack yet.
- **Pruning** old header versions, tries' sources or events, and `VACUUM`: whether history may go is the maintainer's call.
