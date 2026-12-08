# Fix 11: one agent source that doesn't compile blocks every reanalysis of a PC project

Severity: medium. Read 00-README.md first for setup, tests and the deliverable. Found while testing fix 01 (PR 345)
on a real Visual C++ 6.0 project.

## Background

`forkengine.reanalyse` changes a project for the app (new build tools, a better analysis, a join), sets it up again
and keeps the change only if the project still builds and the game still rebuilds byte for byte. For a PC project
"set it up again" is the manifest's setup commands: `python tools/configure.py ...` then `ninja prepare`.
`prepare` is every compiled object (`configure.py:212`) and ninja runs it without `-k`. So one source in `src/` that
doesn't compile, which is normal while agents work (`build_all` uses `-k 0` for that reason,
`forks/project.py:1023`), makes setup fail. Then every change is taken back with "the game no longer built with
it", whatever the change was.

## Files (lines at main db5a81c; PR 345 shifts forkengine.py by about +40)

- `src/decompnet/app/forkengine.py`
  - `reanalyse` (:955): `setup = [fp.run(cmd, log=log)[0] for cmd in fp.setup_commands(version)]` (:989), and
    `kept = all(setup) and ...` (:992). If setup fails, the step is undone with "no longer built" (:999).
  - Other callers that go through it: `propose_join` (:3679, reanalyse at :3723) and `report_boundary` (:3749,
    reanalyse at :3803). An agent's join or boundary report is refused with "the game no longer rebuilt byte for
    byte with it" (:3725, :3805) when the real reason is someone else's broken source.
- `src/decompnet/consoles/pc/__init__.py`
  - `on_start` (:179): analysis steps 2-7 (:267) and the tools update (:270) all go through `reanalyse`.
  - `reimport` (:285, reanalyse at :310).
  - `check_rebuild` (:313-319) runs `ninja prepare` again (silently) and its docstring already expects broken
    sources: "a file that no longer compiles keeps the object it had".
- `src/decompnet/consoles/pc/scratch.py:3076`: the setup commands a PC project's manifest gets.
- `src/decompnet/forks/project.py`: `run` (:608, has `failed=` to collect ninja's FAILED targets), `failed_units`
  (:934), `build_all` (:1023).

## The problem, as seen

A real Visual C++ 6.0 game's test project has one agent source that doesn't compile:

```
FAILED: [code=2] build/<version>/src/auto/text_0x046F1E0.obj
src/auto/text_0x046F1E0.cpp(11) : error C2040: 'D_0051E598' : 'char [1]' differs in levels of indirection from 'short'
src/auto/text_0x046F1E0.cpp(15) : error C4234: nonstandard extension used : '__thiscall' keyword reserved for future use
ninja: build stopped: subcommand failed.
```

At app start the tools update was taken back ("the game no longer built with it"). It fails the same way with the
old tools, so it isn't the update's doing. Because `on_start` records the tools version as tried even when it was
taken back, the project never gets newer tools, and none of the other steps can ever be kept either. No matches
were lost: only changes are blocked.

Side note: the file name `text_0x046F1E0.cpp` (with `0x`) doesn't follow the `text_<address>.cpp` pattern. It may
have been made by an agent by hand. Worth a look, but it's not this issue.

## How to reproduce

Never copy any part of the game (its .exe, `orig/`, the delinked objects in `build/`, or its sources' content)
into the repo, a test, an issue or a PR. Repro steps run on local scratch copies only.

1. Without compilers (the test to add): use the pattern of PR 345's
   `test_new_build_tools_that_lose_a_match_are_taken_back` (`tests/test_pc.py`, after
   `test_two_renames_at_once_both_reach_every_file`). A registered PC project with `ForkProject.setup_commands`
   monkeypatched to commands where `ninja prepare` fails because of one unit, a fake `git`, a stubbed
   `check_rebuild`. A step that changes `tools/` is taken back even though the same unit fails before the step.
2. With the demo game (needs Visual C++, Ghidra and objdiff, like the tests marked `needs_tools`): the module fixture
   `pc` (`tests/test_pc.py:755`) makes a PC project from `projects/demo-pc`. Add a source with a compile error
   that isn't the game's, for example a file holding `short D_00500000; char D_00500000[1];` (error C2040, as
   above), then `net.forks.reanalyse(slug, step, paths=("tools",))` with a step that changes a comment in
   `tools/names.py`. Today it's taken back.
3. On the user's Mac, with the scratch copy of that game that PR 345's testing already made (nothing to copy again):
   - scratch home: `~/tmp/pr345/home` (its `.decomp/decomp.db` is a read-only backup; the project is
     `~/tmp/pr345/home/<game>-<game>`, which has the broken source above);
   - driver: `~/tmp/pr345/realgame.py` (runs what `on_start` runs, on the copy only; prints any failing build
     step's output after `!!! step failed:`);
   - the run that shows it: `~/tmp/pr345/<game>-update2.log`, lines 413-433 (the setup step) and 841-861 (the
     same failure after the change was taken back).

   Command, from the clone being worked on:
   ```
   script ~/tmp/pr345/<game>-issue11.log uv run python ~/tmp/pr345/realgame.py /Users/risner/tmp/pr345/home <game>-<game> update
   ```
   Today: `!!! step failed: ninja prepare`, and the feed line ends "was taken back: the game no longer built
   with it". After the fix: the tools are kept (or taken back only for a reason of their own), and lost matches
   stay 0. If the copy gets messed up, remake it from `~/Decomp/<game>-<game>` (a test project) with
   `cp -Rp`, and the database with `sqlite3 "file:/Users/risner/Decomp/.decomp/decomp.db?mode=ro" ".backup ..."`.

## What the fix should do

- Count against a step only what the step broke: a unit that didn't build before the step and still doesn't after
  it isn't the step's doing. Units the step makes fail (that built before) still take it back.
- One way: run setup's ninja with `-k 0` (or `build_all`) and collect FAILED targets (`run(..., failed=...)`,
  `failed_units`), once before the step and once after. Keep the step when the after set is no bigger than the
  before set (a step may mend a unit; that's fine), and say in the feed when sources that didn't build were left
  aside.
- `check_rebuild` already works with broken sources (they keep their last object). Check whether the rebuild's
  "identical" result needs that object to exist: a broken source that never built has no object.
- Keep the messages true: when the step is taken back because a unit it touched no longer builds, name the unit.
  `propose_join` and `report_boundary` should tell the agent the real reason.
- `on_start` records the tools version as tried even when the step was taken back (`pc/__init__.py:271`). Decide
  whether a step taken back only because of broken sources (with the fix: never) should be retried at a later
  start. Ask the user before changing that.

## Tests to add

- The test from repro 1: a unit that fails before and after the step doesn't take it back; a unit that built before
  and fails after does, and is named in the feed.
- A `propose_join` (or `report_boundary`) case with an unrelated broken source: the join is kept.
- The demo-based check from repro 2, marked like the other `needs_tools` tests, if it runs in reasonable time.

## Related PRs

PR 345 (fix 01) changes `reanalyse` (the `matches=` guard, `_lost_matches`, which already counts a matched function
in a unit that doesn't build as lost). Build on main after it merges, or on its branch
`fix/names-nested-symbols`, and keep the two checks consistent.
