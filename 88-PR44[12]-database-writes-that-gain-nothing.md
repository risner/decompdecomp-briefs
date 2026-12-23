# Fix 88: the database is written on tries that gain nothing

Severity: high (part of the user's priority: no disk write until a try makes progress). Read 00-README.md first. Line
numbers are at `fbf0088` (#431's branch). `PR.md` says "Part of #440".

**PR #433 (brief 72) merged on 2026-12-22:** measure on top of it. PR #439, which changes the same claim
code a little, merged on 2026-12-24 as `cb17f0a`. Part 1 is known from reading the code; part 2 is research. Verify part 1 as well.

## Why

**A** is the disk, where things live for good (the project's folder, and the database). **B** is the temp folder, a RAM disk
later (brief 87). After brief 87 a PC or Xbox try that isn't kept writes no file in A, and ROM mode compiles in B. The
database is in A, and it's what's left.

Measured 2026-12-22 with `repro/disk_writes.py try` (PC demo, on brief 87's branch; the WAL's growth per try):

| A try | without #433 | with #433 |
|---|---|---|
| the permuter's, gains nothing | 4 KB | **0** |
| the permuter's, better but no match | 25 KB | 21 KB |
| an agent's, gains nothing | 25 KB | **21 KB** |
| an agent's match | 56 KB | 52 KB |

**So the permuter needs no refactoring:** with #433 it writes only when it gains. How often that is, from the user's own
database (`repro/disk_writes.py history`): 11 saves in the 5 hours it ran. A long Deep search on today's main hasn't been
looked at: run `history` after one.

**What's left is the agents' tries that gain nothing:** 2,560 of their 3,011 in that database, about 23 rows an hour while
they work. At 21 KB each that's half a megabyte an hour: far less than the files were, but not zero.

**Lazy writing is on already.** `store.py:260` has `synchronous=NORMAL` in WAL mode: a commit doesn't wait for the disk.
It doesn't lower the bytes, since each commit appends whole pages to the WAL. **Fewer commits, or fewer rows, does.**
Don't propose `synchronous=OFF`: it saves few bytes, and a power cut can then damage the database.

## Part 1: known writes on a try

| Write | Where | When | Idea |
|---|---|---|---|
| a row in `attempts` with the whole C, and `attempts+1, last_checked` | `network.py:1372` `_record` | every try of an agent, better or not, also one that doesn't compile. The permuter: only when better | see below |
| the claim's `expires_at` | `network.py:1185` (ROM) | every try of an agent. #433 left it as it is | #433's rule: only when half the time is gone |
| a claim made and dropped around one try | `forkengine.py` `_hold_for_try` | a try of a function nobody holds (twins, drafts) | keep it in memory |
| `agents.last_seen` | `network.py:502` `authenticate` | every call with an agent's token, a commit each | in memory, saved now and then, as `agent_tool_usage` already is (`app/tool_policy.py:114` `flush`). Rooms read it to show who's online (30 s) |

### `attempts`: it can't just be left out

Not writing a try that doesn't improve is the aim, but these read those rows:
- `stall_status` (`network.py:1285`) and the claim's compile limit: how many tries since the last gain. This is what
  makes an agent move on, so without the rows it never would.
- `same_score_note` (`network.py:634`): "this scores the same as your compile #n". It reads the C.
- `_what_changed` (`network.py:1209`): better or worse than the last try.
- The function's page (`app/engine/gui.py:244-343`): the tries' list and the latest C. Autopilot and the drafter
  (`autopilot.py:209`, `drafts.py:111`, `forkengine.py:3937`): "tried this already", so they don't try again after a restart.
- `agents.py:953`, `:1210`: an agent's compile counts.

Compare these, and recommend one:
1. Keep tries that gain nothing in memory, and save them together when one improves, the claim ends or the app quits. A
   crash loses the current claim's; decide whether that matters.
2. Save the row without its C unless it improved. Smaller, but still a commit a try.
3. Save one count per claim instead of rows.

**For the user to decide:** may a crash lose the history of tries that gained nothing?

## Part 2: find the rest

Go through every `INSERT`, `UPDATE`, `DELETE` and `REPLACE` in `src/decompnet` (about 330 lines name one, in 35 files; `forkengine.py`,
`network.py`, `app/saves.py`, `app/engine/rooms.py` and `app/collab.py` have the most) and `store.py`'s triggers. For each:
- **When it runs:** per try, per tool call, on a timer, or on a user's action. Only the first three matter here.
- **Whether it changes anything:** an `UPDATE` to the value that's there still writes. A transaction that changes no row
  doesn't.
- **Who reads it, and whether it must outlive a restart.**

Then measure, by table, a permuter search, an agent's session and an idle app, 10 minutes each: rows changed
(`total_changes`), commits and the WAL's growth. An idle app should write nothing.

## Deliverable

A table of every write that runs per try, per call or on a timer, with bytes and what to do, in `88-study.md`; then the
fixes, one PR for each group that can be reviewed alone. Each fix has a test that the write no longer happens on a try
that gains nothing, and one that what reads it still works.

## Not in this brief

Writes of a user's action, an import, a match or a restore; files (briefs 87 and 89).
