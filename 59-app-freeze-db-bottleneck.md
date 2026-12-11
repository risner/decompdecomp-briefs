# Fix 59: the app freezes from a database bottleneck on a heavily used ROM project

Severity: medium (one reporter, on RetroReversing's fork; they can make it happen on demand). Read 00-README.md first
for setup, who runs what, and the deliverables. Line numbers here are at `19328fd` (1.0.11-alpha.3, main on
2026-12-10) for n-delic/decompdecomp, and at `6ec9a72` (main on 2026-12-11) for RetroReversing/decompdecomp. This
brief merges the user's (from the Discord report) and the reporter's own (dated 2026-12-12; related app defects are
in briefs 60, 62 and 64). Don't assume anything in it is correct: check every claim against the code, question the
assumptions, and correct them where they're wrong.

## The report

From decompdecomp's Discord (2026-12-09 to 12-11), a GBA project (agbcc, about 4,900 functions, 4,334 matched):

- **RetroReversing's fork** (github.com/RetroReversing/decompdecomp), not n-delic's, running inside WSL on Windows 11;
  a second project runs on CachyOS Linux.
- 1.44 million compiles in about a month, not counting Deep permuter passes; a 13.72 GB database that Retro's
  cleaner barely shrinks.
- **Repeatable lock-up:** the Deep permuter (4-6 functions at once) plus one agent and one MCP agent. Background
  work queues up waiting to write to the database until the app stops responding. Letting background work finish
  first, and using MCP only for targeted work, keeps it stable.
- The project can't simply be started again: about 500 functions the GBA import missed were added to its database
  by hand (briefs 60 and 62).

## The reporter's findings (from inside Retro's fork)

Written by the reporter from the app's own diagnostics, on an earlier version of Retro's fork. Everything named here
exists at `6ec9a72`, with the line numbers moved a little: `app/progress.py` `_sync` is at :2843 (the stack says
:2845) and its "Comparing saved files" phase at :2505; `app/saves.py` `_remember_revision` is at :560 (not :529);
`app/project_lock.py:63` starts the `project-lock-diagnostics` thread; `writer_gate.py` locks with `flock` on Linux
and `msvcrt.locking` on Windows (:55-66); `app/history_summary.py` has `summary` (:30-45) and `recency` (:83).

**Check with the reporter which machine this was.** `flock`, `futex`, 31 GiB of RAM and a 6.9 GB database with
1.29 million attempts don't match the Discord figures (13.72 GB, 1.44 million compiles, Windows 11): the app runs inside
WSL (the user confirmed), so the size difference is a different date or the CachyOS project: ask.

### The symptom

Repeated hangs left no exception in the log; the app simply stopped. Each freeze needed a forced stop (the operator
killed it after about 75 s) and a detached restart. The database and manifest validated afterwards every time.

Two distinct signatures were measured, and they need different explanations:

- **Lock/verification stall.** High CPU (50–93%) and high memory (3.3–7.8 GB RSS). The project lock was held for
  seconds to minutes inside saved-file verification, with tool calls and autosave queued behind it.
- **CPU-bound deep pass.** 97% CPU but only ~211 MB RSS, with a deep-permutation pass active when logging stopped and
  no output for hours. Memory and lock pressure do not explain this one; it is a loop or stall inside the deep pass.

### Evidence

- 51 `project-lock-diagnostics` warnings, 29 in phase "Comparing saved files". Owners held the lock 5–16 s inside
  `progress.py:_sync` (`_merge_manifest`, `_hash`, `_reconcile_renames`, match-commit snapshots); DB writes waited
  2.9–4.1 s behind `_sync`; `history_summary.py:86` did full scans up to 3.7 s.
- The worst stall was a **485-second project-lock hold** in `_sync` phase "Comparing saved files". The stack was
  `project_lock → _sync:2845 → saves.py:_remember_revision:529 → store.py:tx → writer_gate.py:hold`. The writer gate
  is an `flock` on `2.sqlite3.writer.lock` shared by the app, `tool_reader_worker`, `permuter_worker` and
  `render_worker_child`, all of which keep the DB open. UI and agent requests sat 230+ s behind the project lock while
  `/api/stats` still answered.
- `/api/map` and `/api/stats` repeatedly took 8–11 s in `history_summary.py:40/86`: `summary()` falls back to a full
  scan of ~1.29M attempts whenever `history_rewrites` records a correction, and `recency()` has no incremental path —
  its cache is invalidated by `history_revisions` on nearly every attempt.
- With 31 GiB RAM but 7.3 GiB swapped and the app at ~9 GB RSS, each random read of the ~6.9 GiB DB was amplified.
- The DB grew to 6–6.9 GB with ~1.1–1.29M attempts and 2.3M `reuse_trials`. Cleanup tools reclaim nothing:
  `reuse_trials` has 0 eligible attempts at 7/14/30-day cutoffs, and compaction would free only ~16 MB of pages.

### Mitigations applied (not a fix)

- Lower `worker_threads` (14 automatic → 4 → 2) and `iterative_threads` (2), lower `reuse_attempts` (32) and longer
  `reuse_seconds` (300), with autopilot still enabled. `maintenance_cpu_percent` was also set to 50.
- Afterwards `/api/stats` answered in 0.08 s (was 10.9 s under load) and instantaneous CPU fell to ~12%, with no new
  project-lock warning. RSS and swap did not drop; that needs a restart or DB compaction. The writer-gate and
  history-summary hot paths remain.
- Deep-pass concurrency (concurrent compiles, functions at a time, threads per function) is a separate control and
  also needs capping before an autopilot/deep-permuter sweep.
- Four leaked judge children (1h47–3h old, sleeping in futex) were removed in one session.

### Why it keeps coming back

Every repair in this collection was made **outside the app's supported write path**: no extent adapter for this
platform, no supported boundary review, no UI function finder, and profile suggestions refused unless already exact.
The app then has to reconcile external DB and manifest edits on the next sync, which adds to the lock pressure that
stalls it. Native extent support, a missed-function finder and a bulk-add/priority path would remove the friction;
until then, edits are batched with the app closed, backed up and validated (briefs 60 and 62).

A stale cached sync error also blocked claim dispatch long after the named claim was gone:
`claim_ahead.py:115 → claim_state.brief → agent_tokens.candidate → core._function → progress.sync → _StillFailing`.
Removing stale priority names and restarting restored dispatch; the app had cleaned its expired claim rows on
shutdown. This is a workflow stall, not a DB freeze, but it has the same "app stopped handing out work" symptom.

## Retro's fork and n-delic's main

Retro's fork has gone a long way from n-delic's: its database is incompatible and kept apart
(`app/edition.py:28-31`, `~/Decomp-RetroReversing`), each project has its own database (`project_store`), the
header lookup is indexed and cached (`network.py:966`), it has a background `VACUUM` (`app/project_vacuum.py`) and
`synchronous=NORMAL` (`store.py:478-484`), and its Deep permuter is about 25 modules (`app/deep_*.py`). So the
reporter can't try n-delic's build on their database, and a cause found in Retro's code may or may not exist here.

Of the reporter's hot paths, n-delic's main has only the start of the worst one: `_sync` (`app/progress.py:873`)
and `_remember_revision` (`app/saves.py:246`), which takes `store.tx`. Main has no writer gate across processes, no
`history_summary`, no project lock and no `claim_ahead`; its writes are serialised by one lock inside one process
(`store.py` `tx` :358).

## Where does the app wait? (py-spy, from the reporter)

The reporter's lock stall already has a stack (the project-lock diagnostics above). The **CPU-bound deep pass** has
none: 97% CPU, no output for hours, no lock held. And Retro's fork writes every thread's stack to
`logs/faulthandler.log` on `SIGUSR1` (`app/diagnostics.py:84-97`, `decomp diagnostics`), but Windows has no
`SIGUSR1`, so a hung app on Windows can't report where it is stuck. py-spy can, from outside the process, on
Windows and Linux. The user sends the reporter the commands (in `{work}-py-spy-windows.md` in
the work directory, written for PowerShell), and they send back:

- three `py-spy dump` outputs taken 10 s apart while the app is locked up, one with `--native`;
- a `py-spy record --idle` profile (speedscope format) from the start of the repro to the lock-up (or crash);
- the end of `decomp.log` and `faulthandler.log` from that run, and the decompdecomp version (Settings, or the
  first lines of `decomp.log`).

Never use `--locals`: it prints local variables, which can hold API keys and source.

From the dumps, write down every thread: what it's waiting on (the store's write lock, `sqlite3` busy, a compile,
a worker pool's queue, the GUI's request handler) and who holds what it waits for. That chain is the cause. Then:

- check whether the same code exists in n-delic's main. If it does, this brief's fix is for it; if it's Retro's
  own, the deliverable is a write-up for the user to pass to Retro's maintainers (`{work}-for-retro.md`), and the
  parts below that do apply to n-delic's main;
- if the dumps show nothing stuck (every thread idle, the GUI just slow), say so: the problem is then the time each
  request takes, and the profile shows where it goes.

## What the py-spy record showed (2026-12-11)

One `py-spy record --idle` from the reporter: py-spy 0.4.4, 497 s, the lock-up reproduced with the Deep permuter and
agents running. The app ran inside WSL (Linux process ids), installed with `uv tool`.
Retro's fork; line numbers below are the reporter's version, near `6ec9a72`. Thread timings assume each thread ran to
the end of the recording. The recording was `--nonblocking`, so a sample can be slightly off.

**The lock-up is a queue on the project lock, behind back-to-back saved-folder syncs.** In the main app process:

- From about 250 s in to the end, about eight threads wait in `ProjectLock.acquire` (`app/project_lock.py:159`)
  without a break: about 200 thread-seconds every 25 s. Before 250 s, almost none.
- Who waits: `Progress._sync_checked` → `_sync_lock` (`app/progress.py:2362`, `:2343`), 1,292 thread-s; the judge's
  `foreground_changed` (`app/progress.py:1734`, from `compile_and_diff`), 139 thread-s; `JudgeMixin._record`
  (`app/engine/judging.py:488`), 89 thread-s. So agents' compiles queue behind the syncs too.
- Who holds it: `Progress._sync`, run 169 times back to back from 250 s on (median 0.2 s, longest 16.5 s, 209 s of
  the last 247 s). The lock is almost never free, so the queue never drains. No sync ran before 250 s.
- Inside `_sync`: parsing the manifest's JSON again and again (`progress.py:2911`, `:2994`, `:2995`, `:2999`,
  `_repair` :515, `_reconcile_renames` :818): about 75 of the 209 s. Rendering the saves (`saves.py` `_render`
  :1015-1021): about 46 s. Writing the manifest's text (`saves.py:388`): 13 s. Reading the saved files
  (`progress.py` `_read` :276, `_read_once` :337): about 15 s. SQL (`_apply_context` `saves.py:1436`,
  `_remember_revision` `saves.py:567`): about 17 s.
- What starts it isn't in the record: something at about 250 s (a match or an improvement, which marks the project
  changed?) makes every caller's sync do real work instead of returning early.

**The permuter worker process re-reads the project for every variant.** Its nine `background-permutation` threads
and its maintenance threads spent about 2,000 thread-seconds inside SQLite reads (`Store._read_rows`, through one
connection's `call_lock`, `payload_storage.py:130-137`): the project's whole symbol list (`app/project_reads.py:40`,
`app/permuter_worker.py:679` `follow_symbol_edits`), the project's config (`app/engine/judging.py:57`
`load_config`), the target's scope (`app/agent_tokens.py:796`, `candidate_scope.py:285`), the diagnostic scope
(`judging.py:165`). And about 460 thread-seconds waiting for the writer gate shared by the processes
(`writer_gate.py:48`), almost all to write each trial's bookkeeping (`app/trial_bookkeeping.py:194`, from
`experiment_evidence.py:101` and `adaptive_repairs.py:130-135`).

Not in this record: the reporter's second signature (a deep pass at 97% CPU for hours). The deep-proposal workers
here mostly wait on their pipes.

**What main shares.** The convoy's shape: main's `Core._project` also syncs on every project lookup
(`app/engine/core.py:76`, `progress.sync(..., background=True)`), and `Progress.sync` takes the project's lock
waiting as long as it takes (`app/progress.py:706`) before it checks whether anything changed. A sync that has real
work holds every project lookup, compile and tool call of that project behind it. Main's `sync` returns early when
the database and folder haven't changed (:719-734); under the Deep permuter and agents they change all the time.
Main has none of the permuter worker's Retro-only code (`trial_bookkeeping`, `experiment_evidence`,
`agent_tokens`, `candidate_scope`, the writer gate).

## n-delic's main: what grows, and what reads all of it

These hold for n-delic's main whatever the reporter's dumps show, and a project with 1.4 million compiles would hit
them. Measure each before fixing it.

### Where things are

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

### Reading the header reads every old version of it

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
- Not the database's waits for the disk: main leaves `synchronous` at SQLite's default (FULL), a wait of about a
  millisecond per commit, far below `_context`'s cost, and in ROM mode a variant commits only `_renew`'s claim
  (`Permuter._score`, `app/permute.py:392`, records an attempt only when it beats the best). PR #357 makes `_renew`
  write about once per search and sets `synchronous=NORMAL`: leave both to it.

Everything else that compiles in ROM mode (agents' `compile_and_diff`, the automatic permuter, autopilot, drafts)
goes through `_context` too: there are 63 calls in `src/`. So the whole app slows down, not just the Deep permuter.

## Before you start

1. Check every claim here (00-README.md), in both forks at the commits named at the top.
2. **Write the reporter's instructions** (`{work}-py-spy-windows.md`, see "Where does the app wait?" above), and ask the user to pass
   them on. Add `sqlite3_analyzer` on the reporter's project database, with the app closed: it reports every
   table's and index's size whatever the schema (Retro's is not main's), and comes in SQLite's
   `sqlite-tools-win-x64` zip. Ask them where Retro's fork keeps that project's database file (under
   `~/Decomp-RetroReversing`), and for the size of its `-wal` file while the Deep permuter runs.
3. **Measure main.** Re-run the `_context` measurement above on today's `upstream/main` (a script that makes a
   `Store`, a project, N header versions of a given size, and times `_context`; keep it in the work directory), also
   with the file bigger than the free memory, or after purging the page cache. Then do the same for `attempts` at
   the reporter's scale: 1.4 million rows across 4,900 functions, sources the size of a GBA function's. Time the
   queries that read it while agents work: `stall_status` (`network.py:1250`, :1262 and :1267), `:616`, `:628`,
   `:1120`, `:1186`, `app/agents.py:953` and `:1210`, `app/collab.py:295-299`, `app/engine/gui.py:244`, with
   `EXPLAIN QUERY PLAN`. Only `idx_attempts_fn(function_id)` and `idx_attempts_agent_time` index it on main;
   Retro's fork added `(function_id, agent_id)` and `(function_id, score, id)` (its `store.py:190`, `:835`).
4. **Ask the reporter which machine and version** their findings above come from (see that section).
5. **Gate: stop and report** with main's measurements (the record above gives Retro's chain of waits) before
   changing anything. The user decides with you which of the fixes below go in, and whether a write-up for Retro's
   maintainers is part of the deliverable.

## What to deliver

- **For Retro's fork:** a written finding (`{work}-for-retro.md`) with each signature, the timings, the chain of
  waits from the dumps, and the mitigation actually applied. The agent writes the procedure; the user (or the
  reporter) does any forced stop, restart and change to the app's files. Don't change installed app files without a
  backup, and record where the backup is.
- **For n-delic's main:** after the gate, the fixes below that apply to it, delivered as 00-README.md says.

## What a fix to main may do (after the gate)

Brief 65 takes the header-lookup fix (`_context`, the other `context_versions` queries, the Deep permuter's
`input_scope`) and #357's `synchronous=NORMAL` and `_renew` changes: don't repeat them here. What's left for this
brief:

- **A project lookup doesn't wait behind someone else's sync.** First reproduce the queue on main: a ROM project
  with thousands of functions and a large manifest, the Deep permuter and two agents, and `py-spy dump` while it's
  slow. If lookups queue in `Progress.sync` (`app/progress.py:706`) as they do in Retro's fork, a `background` sync
  (the one `Core._project` makes, `app/engine/core.py:76`) could skip when another thread is already syncing that
  project (`acquire(blocking=False)`), since that sync reads the folder for it too. Check every caller of
  `_project` can live with a sync that's a moment behind; a forced sync (`force=True`) still waits.
- **Queries on `attempts` use an index** where step 3 found one reading many rows (for example `(function_id,
  agent_id)` for `stall_status`), each with a comment giving its measured time before and after.
- Whatever the reporter's dumps show waiting in code main shares with Retro's fork.
- **Not in this PR** (say so in `PR.md`'s "Not in this PR", as questions for review): pruning old header versions,
  old attempts' sources or old events, and reclaiming the space (`VACUUM`, or `auto_vacuum`). The history may be
  used (rooms, the export, a function's past tries in the GUI), so deleting it is the maintainer's call. Measure how
  big each table is on the databases you have, and give the numbers.

## Tests

- For each `attempts` index added: `EXPLAIN QUERY PLAN` shows the query using it.
- A timing check is not a test (it's flaky under load): put the before/after numbers in `PR.md` instead, at 1.4
  million attempts.
- For anything found from the dumps: a test that fails without the fix.

## Checks (on the reporter's side)

- Compare `/api/stats` latency before and after: a fast stats endpoint with a still-large database means the
  mitigation worked without reclaiming space.
- After any forced stop, validate both the database and the manifest before resuming.
