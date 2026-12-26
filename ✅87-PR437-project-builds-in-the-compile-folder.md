# Fix 87: a game started from scratch writes its tries in the temp folder, not in its project

Severity: high (the user's priority). Read 00-README.md first for setup, tests and the deliverables. Rewritten
2026-12-22 after measuring; the first version moved only part of what a try writes. Line numbers here are at `fbf0088`
(#431's branch).

**Depends on PR #431 (brief 73, merged)**, which adds the compile folder. It doesn't depend on #433 (brief 72). Part of issue #440.

## The goal

**A** is where a file lives for good, on the disk: the project's folder. **B** is the temp folder, on the disk today and a RAM
disk later. Briefs 88 and 89 use the same names.

No byte is written to A until a try makes progress; everything else goes to B. Getting there takes several PRs: this one
moves the files a try writes from A to B, and a later one makes B a RAM disk.

- B is where #431's compiles work (`compiler.chosen_compile_dir()`): the compile folder when there is one, else `/dev/shm`
  on Linux and the app's own `.decomp/tmp` elsewhere.
- A try goes straight there from the agent or the permuter. It's never written to the project first.
- A try writes nothing that main doesn't. B itself is made once each time the app runs (below).
- The database isn't part of this: brief 88.

## What a try writes on main

`ForkEngine._attempt` (`src/decompnet/app/forkengine.py:3383`). Measured on macOS (APFS), PC demo, Visual C++ 6.0 through
wibo, by `ioreg`'s `Bytes (Write)` on a disk image holding only this. The total is steady at 40 KB; the split moves by
several KB from run to run.

| What | Where on main | KB per try |
|---|---|---|
| the compiler's temp files | the system's temp folder already | 15-19 |
| the object, twice (`names.py` rewrites it) | `build/<version>/src/` | 3-11 |
| ninja's log | the project's root | 7-13 |
| the source file, twice (the try, then put back) | `src/` | 4-11 |

## What the PR does

1. **The app builds in a working copy in B** (`ForkProject.working_copy`): the project's sources, headers, config, tools and
   build files, copied, with links to `orig/` and the delinked originals. It starts with A's objects and ninja's log, so
   only what's out of date is built. What changes in A (an editor, a pull, a split) is copied again at the next use.
2. **What builds or reads objects uses it** (`ForkEngine.work`): tries, `edit_file`, `try_compiler`, `search_flags`,
   `try_recipes`, range checks, progress reports, briefs and diffs. Each makes its change in B and takes it back there when
   it fails.
3. **A is written only with what's kept** (`ForkProject.save`): the source, header or config file. Its objects
   and ninja's log are written once, at the first use after the app starts, and only when something kept since made them out
   of date: else each start built it again in B, every file of it after a header edit.

   | Result | A written? |
   |---|---|
   | an agent's try: better than its best, or its first that scores | yes |
   | an agent's try: a tie or worse (main wrote a tie) | no |
   | the permuter's: a match | yes |
   | the permuter's: better but no match | no (the database only, as on main) |
   | `edit_file`: every match kept | yes |
   | `edit_file`, `try_compiler`: anything else | no |

4. **The build steps' temp files** (`TMPDIR`; `TEMP` and `TMP` on Windows) go in the compile folder.

**What B costs:** it's made once per project each time the app runs, and removed when it quits. Until B is a RAM disk that's a
write main doesn't make: 6 MB for a game of 322 source files, 84 MB for one of 7,000. A try writes no more than on main.

**Measure it** with `repro/disk_writes.py try` (its docstring says how): bytes per try in A, B and the database.

## Not the first version's design

It linked `build/<version>/src` into the RAM disk and moved ninja's log with `builddir`. That left the source file on the
disk, and after a restart the link pointed nowhere: `ninja` run by hand stopped with `mkdir(build/...): No such file or
directory`. Here the project is always whole.

## What's left

- **GameCube, Wii, DS and PS4:** still built in A; only item 4 applies. Brief 89.
- **Wine:** it sets `TMPDIR`, `TEMP` and `TMP` aside, so its compilers' temp files stay in its prefix.
- **`split_file`, joins, imports, a new analysis, the rebuild check:** they build in A. Each is one action, not one per try.
  `repro/disk_writes.py history` counts splits: none beside 1,380 matches in the user's database (2026-12-22).
- **Tests:** CI has no Visual C++, so `tests/test_tries_in_temp.py` runs only on a developer's computer.

## For the RAM disk PR

- On a Mac, use APFS, not HFS+. With the whole project on an HFS+ RAM disk (times to the second), tries took 31 ms instead
  of 300: too fast to have compiled, most likely because ninja saw no change.
- WSL compiles in its own disk, which a RAM disk on Windows doesn't cover.
