# Fix 21: compiles wear out SSDs; let them work on a RAM disk

Severity: medium-high. Read 00-README.md first for setup, tests and the deliverable. Line numbers in "The problem" are
at `906f7bc` (main on 2026-12-02). Work so far is draft PR #357 (fork risner/decompdecomp, branch
`perf/compiles-spare-the-ssd`), based on `906f7bc` plus #352's commit; #352 has since merged. See "Where the work
stands".

**What's left here:** PR #357 won't merge as it was; its parts are briefs of their own. Issue #440 tracks them all, so each
PR says "Part of #440".
- Brief 72 (PR #433, merged): the claim write in project mode.
- Brief 73 (PR #431, merged): ROM-mode compiles that run directly on the computer. It replaced this PR's compile folder
  (`work_parent`, `configure_work_dir`) with its own (`chosen_compile_dir`, `configure_compile_dir`) and dropped `TMPDIR`
  from the order.
- PR #398 (brief 63, merged): `synchronous=NORMAL` and the Deep permuter's claim.
- Brief 87 (PR #437, merged): a PC or Xbox project's own build, objects and ninja log (report 1). Brief 89 (PR #449, merged)
  does the same for GameCube, Wii, DS and PS4. They replace `forks/memory.py` and the `builddir` change.
- Brief 88 (PRs #441 and #442, merged) is what's left of the database.

**What no PR has yet** (2026-12-25): the branch `perf/compiles-spare-the-ssd` in `~/tmp/pr357/357-trim/decompdecomp`, on main
at `724b4d5`, one commit per feature, each with its docs. 1, 2, and 3 to 5 together become three PRs, in this order; 6 stays in PR #357, which
merges last. Their diffs are in `~/tmp/pr357/357-trim/diffs`, since a rebase changes the commits:

| Commit | Brief | Feature | Needs |
|---|---|---|---|
| 1 | 36 | compilers in WSL work in WSL's `/dev/shm` (report 2) | nothing |
| 2 | 38 | the macOS Linux runner's work folder and transfer file go in the compile folder | 1 (a few lines) |
| 3 | 83 | a compile folder that fills or goes away no longer fails the compile in it; 256 MB free needed; how to make a RAM disk | 1 (`ROOM_NEEDED`) |
| 4 | 83 | the empty folder a RAM disk was mounted on isn't used | 3 |
| 5 | 83 | Settings (Check) and the home page say where compiles work | 3 |
| 6 | this one | Require it: compiles stop, with the project's helpers | 3, 5 |

#431 left 3's room check and 4 out on purpose (`_why_unusable`'s docstring said so). 6 covers ROM projects only: since #437
merged (2026-12-26), `project_work_dir` calls `chosen_compile_dir`, which raises `WorkDirProblem` with Require it, and `ForkEngine` has to
stop the project's helpers for it as `Network._compile` does. Not in the branch: Wine's `_CL_*` files, never written.

Everything below describes PR #357 as it was on 2026-12-15 and is kept for the reasons and the measurements. Its names,
line numbers, folder order and next steps are out of date.

## Who reported it, and what they run

The PR is only worth sending if it fixes these two reports. Fix what they hit; add nothing else.

1. **A Windows PC game on a Mac Studio (macOS).** This was the Deep permuter, probably with several searches at once.
   The user's Mac Studio SSD can't be replaced, and it wrote 36.9 TB in a week. Others saw SSD life go from 57% to
   54% in about two weeks, and about 3% in a week.
2. **A PS2 game on Windows 11**, compiled with EE-GCC 2.95.2, which runs in WSL.

These two reports cover the app's two ways of compiling (`src/decompnet/consoles/__init__.py:8-38`):

- **ROM mode** covers N64, PS1, PS2, PS3, PSP and GBA (the PS2 report). The app compiles each try itself through
  `compiler.compile_source` (`src/decompnet/compiler.py:207`).
- **PROJECT (fork) mode** covers PC, Xbox, PS4, GameCube, Wii and DS (the PC report). Each try is built by the
  project's own ninja build in the project's folder. `ForkEngine._attempt` (`src/decompnet/app/forkengine.py:3205`):
  1. writes the unit's source with `_rewrite` (:96);
  2. builds the unit's object with ninja (`_build_units` :644, `_build_all` :648, through `forks/project.py`);
  3. puts the source back and builds again.

  On PC, cl.exe runs under Wine (on macOS and Linux), then `tools/names.py` writes the object a second time
  (`consoles/pc/project_template/tools/names.py:120`). `compile_source` is never called for these tries.

A fix that only changes `compile_source` doesn't touch the PC report at all. That was the first version's mistake. A
valid fix has to cover every compiler in both ROM and PROJECT mode.

## The problem (at 906f7bc)

ROM mode, every compile:

- `compile_source` makes a `tempfile.TemporaryDirectory` (`compiler.py:217`) in the system temp folder, which is on
  the SSD. It holds the source, a copy of the project's headers (its `context.h` can be several MB) and the object.
- WSL (the PS2 report) adds a second copy. `wsl.stage_dir()` (`wsl.py:134-136`) is `/tmp/decompnet-…` inside WSL,
  which sits on WSL's virtual disk, a file on the Windows SSD. The script that runs the compile also goes to
  Windows' TEMP.
- GCC without `-pipe` writes its assembly to `TMPDIR`.

PROJECT mode, every try:

- The unit's `.cpp` is written twice (the try, then the original).
- The object is built twice under `build/<version>/src/...`, and on PC each build writes it twice (cl.exe, then
  names.py).
- ninja appends to `.ninja_log` and `.ninja_deps` in the project's root. `configure.py` sets no `builddir`
  (`pc/project_template/tools/configure.py:63` has `BUILD`).
- cl.exe under Wine writes `_CL_*` temp files to Wine's TEMP, which Wine sets from its own registry in the prefix.
- `build.py`/`names.py`'s own temp files go to `TMPDIR`.

Both modes:

- The database is SQLite in WAL mode. Each commit was a forced sync.
- The Deep permuter's `Search._renew` (`app/deep_permuter.py:90`) ran `UPDATE claims` before every variant: one
  4 KB WAL page plus a sync each time, about 4 GB per million variants.

The repeat cache (`network.py` `repeat_of`, `compile_key`) only skips source that's exactly the same. That stays as
it is: you can't tell whether a different source gives the same object without compiling it.

## Measured on the Mac (MyDemo, a PC game, one Deep permuter search, at commit 379c55f)

`fs_usage -w -f diskio` showed about 2.7 MB a minute going to the SSD:

| Source | MB/min |
|---|---|
| `.ninja_log` | 0.93 |
| Wine `_CL_*` | 0.63 |
| unit `.cpp` | 0.51 |
| database | 0.49 |
| objects | 0.09 |

macOS's page cache keeps most short-lived rewrites off the SSD, so the real problem is many searches at once on a
big machine. py-spy showed most of the time spent waiting for each cl.exe to start under Wine. That's a possible
later perf brief, not part of this one.

## Constraints

- The app can't mount a tmpfs or RAM disk itself: that needs root, admin, or `CAP_SYS_ADMIN`. Making the RAM disk is
  the user's step. The guide shows one way on macOS (HFS+ with `hdiutil`/`diskutil`) and names AIM Toolkit for
  Windows. It doesn't claim RAM disks are impossible anywhere.
- Linux's `/dev/shm` and WSL's `/dev/shm` are already memory, so use them without the user doing anything.
- A disk problem must never reach helper agents as a failed compile (it wastes their tokens). Fail gracefully: stop
  the project's helpers, and say why in the log, on their cards and on the home page.
- It must work on Linux, Windows and macOS.

## What a fix does (all done in PR #357 unless marked open)

ROM mode (`compiler.py`, `wsl.py`):

- **The compile folder.** `compiler.work_parent()` picks, in order:
  1. Settings → Compile folder (`DECOMP_COMPILE_DIR` overrides it for one launch);
  2. `TMPDIR`/`TEMP`/`TMP`;
  3. `/dev/shm` on Linux while it has `ROOM_NEEDED` (256 MB) free;
  4. the system temp folder.

  A folder that's missing, relative, unwritable, under 256 MB free, or a former mount point that isn't mounted any
  more is skipped, with one log line per folder and problem (`compile_dir_mount` in Settings, `is_mount_point`).
- **Require it.** If the folder can't be used, `compile_source` raises `WorkDirProblem`. This is deliberately not a
  failed `CompileResult`: about twenty callers would mistake that for C that doesn't compile.
  - `Network._compile` calls `on_compiles_stopped(slug, why)`, and server.py uses it to stop that project's
    helpers.
  - The permuter, autopilot, Deep permuter and drafts catch it and stop quietly.
- **Mid-compile.** A failed compile checks `_usable(parent)` before its files are removed.
  - If the folder went away: retry in TMPDIR or the system temp, or stop if it's required.
  - If it filled: retry once in the same folder if it's required, and stop on a second fill in a row. Fills are
    counted, logged at the 1st, 10th and 100th, and shown in Settings and on the home page.
- **Helper files follow the compile's folder** (`use_work_dir`/`active_work_parent`): the WSL script and the
  Linux runner's transfer file. An unsandboxed compiler gets `TMPDIR` (TEMP/TMP on Windows) inside its work folder.
- **WSL** (the PS2 report):
  - `stage_dir()` is `/dev/shm` when it's a writable tmpfs, not `inode64` (old 32-bit compilers), and has 256 MB
    free. Otherwise it's `/tmp`. It's probed once under a lock and retried after 60 s with no answer.
  - The script exports `TMPDIR`.
  - `wsl.sees` checks that WSL can see a chosen compile folder.
  - With no folder chosen, a WSL compile's work folder is WSL's own `/dev/shm` through
    `\\wsl.localhost\<distro>\dev\shm` (`wsl.windows_shm()`, with `wsl.path()` handling UNC paths). That leaves the
    PS2 user's compiles nothing to write to the SSD and nothing to set up (fix-21-7).

PROJECT mode (`forks/memory.py`, new in fix-21-7):

- When the compile folder is memory (the chosen folder, or `/dev/shm`; `compiler.memory_parent()`):
  - `build/<version>/src` moves to `<folder>/decompdecomp-builds/<name>-<sha1>/` and is linked back (a symlink, or a
    junction on Windows). Built objects are copied across, and the folder is rebuilt after a restart.
  - `memory.prune` clears gone projects at startup.
  - The project's build gets `TMPDIR` (TEMP/TMP on Windows) inside it.
- The PC and PS4 `configure.py` set ninja's `builddir` to `build/<version>/src`, so `.ninja_log`/`.ninja_deps` go
  there too. Existing projects pick this up through the usual tools update, then rebuild once.
- **Require it** also covers project builds (`ForkEngine._compile_folder_usable`).

Both modes:

- `synchronous=NORMAL` (`store.SYNCHRONOUS`). The database can't be damaged by it, but a power cut can lose the last
  few commits. The guide says so.
- `_renew` reads first and writes only when the hold is more than `RENEW_SLACK` (60 s) short: about once per search.
- Fork mode's claim renewal (`ForkEngine._attempt`, the `MAX(expires_at, …)` hunk in `58f7bbe`) is split out as
  brief 72, to land on its own from main.
- The compile work folder and cached include/context directory for host-run ROM compiles (sandbox `none`/`bwrap`);
  WSL/Linux-runner staging and PROJECT-mode objects stay here) are split out as brief 73, to land on its own from
  main. Brief 73 is a smaller first piece: no `Require it`, status, `/dev/shm` auto-pick, mount tracking or fill
  counting.

Docs: GUIDE.md "Compiles and your SSD" (with "What still goes to the disk"), README, CONTRIBUTING, CONVENTIONS and
ROADMAP.

### Still open

- **Wine's `_CL_*` temp files (0.63 MB/min on the Mac).** Wine takes cl.exe's TEMP from its registry, so moving them
  means setting `HKCU\Environment` TEMP/TMP in decompdecomp's Wine prefix to a Windows path that maps to the compile
  folder. The user hasn't decided yet whether this goes in.
- **The unit `.cpp` written twice per try in the project's folder.** This is left on the disk; macOS writes only
  the changed 4 KB pages.
- **The database's remaining writes** (matches, improvements, attempts). These are needed.

## Where the work stands (2026-12-10; rebased 2026-12-15)

- **2026-12-15: rebased onto `upstream/main` (`a7b46a0`) and force-pushed (`58f7bbe`).** The first commit's conflicts
  (`store.py`'s comment over `SYNCHRONOUS`, `tests/test_deep_permuter.py`) were resolved with
  `357-store-resolved.diff` in `~/tmp/decomp-PC/prs/357-ssd`; #398's `SYNCHRONOUS`, `RENEW_SLACK` and claim test drop
  out as already on main. The commits are now `7273145`, `8da162b` and `58f7bbe`. Mac full run: 2490 passed, 163
  skipped (`357-rebase-full.log`). Steps 0 and 1 below are done; 2 to 5 are left.

- PR #357 is a draft. Its branch has three commits of its own on top of `906f7bc` and #352's `f109395`:
  - `8414404` the first version (ROM mode);
  - `379c55f` v4 plus two external reviews;
  - `4c46d18` "Extend ram disk writes to projects": fix-21-7 (the PS2 WSL default and PROJECT mode,
    `forks/memory.py`, ninja's `builddir`).
- It's no longer stacked: #352 merged on 2026-12-03 (squashed, as `a815ad8`). So did brief 23's fix for the
  `agents.py` race (#362, 2026-12-10), the one failure in the macOS full run.
- Its three commits apply cleanly on today's `upstream/main` (`19328fd`, 2026-12-10); checked with a cherry-pick.
  Line numbers in this brief are still at `906f7bc`: find code by name.
- Tests for fix-21-7, before the rebase:
  - On Linux, 1970 passed.
  - On macOS, the targeted run gave 329 passed and 1 skipped. The full run gave 2261 passed, 182 skipped and 1
    failed (the `agents.py` race above).
  - ruff is clean.
- Next steps for the user:
  0. Brief 63's PR (#398) merged on 2026-12-15 (squashed, `e2ac5ff`): main now has this PR's `synchronous=NORMAL`
     (`store.SYNCHRONOUS`) and `_renew`'s `RENEW_SLACK`. Rebase onto `upstream/main` and drop those two hunks.
  1. Rebase the branch onto `upstream/main` (step 0). `f109395` drops out, since
     `a815ad8` has the same change. Then run ruff and the full tests again (`script`), and push with
     `--force-with-lease`.
  2. On the Mac, set Settings → Compile folder to the RAM disk and run `sudo fs_usage -w -f diskio` during a
     MyDemo Deep permuter search. `.obj` and `.ninja_log` should be gone from the SSD list.
  3. On the Windows PC, reclone and run `tests/test_wsl.py`. The real WSL compile must pass (not skip) using
     `\\wsl.localhost\Debian\dev\shm`.
  4. Decide on Wine's `_CL_*` files.
  5. Write `PR4f.md`, the PR text built from `PR4e.md` (which covers ROM mode only), with both machines' results,
     and take the PR out of draft.
- Files are in `~/tmp/pr357`: the diffs `fix-21*.diff`, `PR4e.md`, logs, the clone `decompdecomp/`, `fs-diskio.log`,
  and `py-spy.log`/`profile.svg`.

## Tests (in `tests/test_disk_writes.py` unless named)

- The folder order, a skipped folder's log line, and Require it stopping compiles.
- Filled or gone mid-compile. Relative, `~` and quoted paths. A former mount point.
- WSL's stage probe: run with `sh` against a stand-in `/proc/mounts` and `df`, including `inode64`, a full
  `/dev/shm` and the distro line. Also `sees`, `windows_shm` and UNC `path()`.
- The runner's transfer file. `PRAGMA synchronous` is NORMAL.
- The stop hook: nothing is recorded. The permuter, Deep search and autopilot stop.
- PROJECT mode: the objects folder moves to memory with its built files, comes back after a restart, goes back to
  disk with no memory folder, and prune clears gone projects. `builddir` is in both templates. The build gets
  TMPDIR.
- `tests/conftest.py`: an autouse fixture sets `compiler.SHM` to a missing path and clears `DECOMP_COMPILE_DIR`.
- `tests/gui_compile_dir.js` (through test_gui.py), `tests/test_app_server.py` (the setting round trip and stopping
  a project's helpers), and `tests/test_deep_permuter.py` (the claim written once per search).
