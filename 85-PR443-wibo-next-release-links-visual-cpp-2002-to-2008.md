# Fix 85: update wibo to its next release, and link Visual C++ .NET 2002 to 2008's /GL games with it instead of wine

Severity: medium (PC and Xbox games of 2002-2008 built with /GL need wine today only for their linker). Read
00-README.md first for setup, tests and the deliverables. It waits for nothing now: brief 42
(PR #413), which adds the PC's harness links, merged on 2026-12-22, and wibo 1.3.0 came out on 2026-12-20. Line numbers here are
at `645c3da` (upstream/main, 2026-12-18) with brief 42's change on top; code moves, so find things by name and give
today's numbers in what you deliver. Branch: `feat/wibo-links-visual-cpp-2002-to-2008`.

## Why

A game built with /GL has its units linked by Visual C++'s own linker, in harness mode. On Linux and macOS that goes
through wine, because the pinned wibo, 1.2.0, can't run those linkers. wibo's source after 1.2.0 can, for .NET 2002 to
2008 SP1. With the next release those games need no wine at all: wibo already compiles them, and decompdecomp downloads
wibo by itself, while the user has to install wine. It's faster too: 14-28 ms a link instead of 110-305 ms (on one Linux
computer, wine's server already running).

## What was measured (2026-12-18, wibo built from source; the table is Linux x86_64)

`repro/wibo-link-matrix.py` in the briefs folder: 9 small C and C++ programs, with /O2, /O1 and /Od, compiled by each
pack's 32-bit compiler, then linked into a DLL and put in a library (`link.exe /lib`). A pass is exit code 0 and the same
file as wine's, timestamps aside.

| Visual C++ | output | wibo 1.2.0 | wibo's source after it (2026-12-09) |
|---|---|---|---|
| 6.0 (no /GL) | DLL, library | passes | passes |
| 7.0, 7.1, 8.0, 8.0 SP1, 9.0, 9.0 SP1, without /GL | DLL | 0 of 162: stops at `lstrcmpiA` or `lstrcmpiW` | 162 of 162 |
| the same, without /GL | library | 162 of 162 | 162 of 162 |
| the same, with /GL | DLL | 0 of 162 | 162 of 162 |
| the same, with /GL | library | 0 of 162: exit 126 | 162 of 162 |
| 10.0, 10.0 SP1, without /GL | DLL | 0 of 54 | 54 of 54 |
| 10.0, 10.0 SP1, with /GL | DLL, library | 0 of 108 | 0 of 108: stops at `EnumSystemLocalesEx` |
| 14.16 | all | 0 of 108 | 0 of 108: stops at `EventRegister` |

- Two changes in wibo were needed: the `lstrcmpi` functions in kernel32, and an `oleaut32` module. With only the first,
  a /GL link stops with exit 126 and says nothing: the linker loads `c2.dll`, which loads OLEAUT32.dll, and wibo had
  none. It leaves an empty output file behind.
- `cl.exe` makes the same objects under both wibos (6.0 to 10.0 SP1, without /GL: every object, timestamp aside).
  A /GL object holds the time in its intermediate code too, so two of them differ even from one wibo: compare the links.
- **macOS (Apple Silicon, Rosetta 2):** the new wibo passes and fails exactly where it does on Linux (6.0 to 10.0 SP1;
  14.16 wasn't run), and `cl.exe` makes the same objects (243 of 243). wibo 1.2.0 is worse there: it can't make a plain
  library with 7.0 or newer either. From 8.0 on it stops at `GetTempPathW`, which wibo's source has since; 7.0 and 7.1
  exit 85 or 99 without a message, cause not found. So the release must have `GetTempPathW` too.
- On a real 2008 SP1 /GL game, 25 of 25 functions matched with the harness links made by wibo (with `$DECOMPNET_WINE`
  set to the new wibo, no code changed), built as 9.0 SP1 and again as 8.0 SP1.
- **Not tried:** the released program itself, a user's own copies, cross-hosted
  linkers (`bin/x86_amd64`), and every other console's compilers under the new wibo.

The table was made with wibo's source of 2026-12-09, not with 1.3.0 itself. Take it as a claim: run the script again
with the released 1.3.0, on the Mac first.

## First: is the release the right one?

wibo 1.3.0 (https://github.com/decompals/wibo/releases/tag/1.3.0) looks right, from reading its source and its release
page on 2026-12-20. Nothing was run:

- It has all three changes: `lstrcmpiA` and `lstrcmpiW`, `GetTempPathW`, and the `oleaut32` module with its
  `test/test_oleaut32.c`.
- It has `wibo-x86_64` and `wibo-macos`, as 1.2.0 does. GitHub gives these sha256s; check them against the files:
  - `wibo-x86_64`: `450e321223362a4c09ddc8606f9d6a5722965c290661be20012a4933740dd3c3`
  - `wibo-macos`: `2fc6f818520bc722cddac353c4b5d4c6fa6d5650417299fed2def3831e05ed89`
- It still has no `EnumSystemLocalesEx` and no `EventRegister`, so 2010's /GL links and 2017 stay on wine.

What's left to do first is the script's table with these files. If a row differs from the one above, stop and say so.

## What the PR does

1. **`src/decompnet/toolchains.toml`, `[wibo]` (:783-800):** `source`, both `url`s and both `sha256`s. An install made
   from the old entry is installed again by itself (`toolchains.changed`, `ensure`): check that it is.
2. **Which linkers wibo runs: a fixed list, never a try.** In the PC template's `tools/configure.py`, beside `runner`
   (:105-123), one function says what runs a version's *linker*: wibo when wibo runs its compiler and it's .NET 2002 to
   2008 (the packs' 7.0 to 9.0 SP1; a user's own copy by its build, 13.x to 15.x), else wine; nothing on Windows.
   Don't run wibo and fall back to wine when it fails: a failed link leaves an empty DLL behind (above), and a crash
   shouldn't be how the build finds out.
3. **`tools/ltcg.py`:** `write_rules` (:117) passes that runner to the `ltcg_support` and `ltcg_link` rules; `support`
   (:204) and `link` (:232) put it in front of the linker, and only ask for wine (`wine_setup`, `keep_wine_server`) when
   it's wine. The DLL folders (`_env_for`) still apply: `WINEPATH` is read by wibo too. Keep the linker's output going to
   a file. `LINK_SECONDS` stays.
4. **The message when wine is missing** must not reach a user whose linker wibo runs. Brief 32 (an early check for
   wine) then applies only to 2010 and newer: say so in it, or in its PR if it's open.
5. **Text that says wibo can't:** `tools/ltcg.py`'s docstring, `src/decompnet/forks/ltcg.py`'s,
   `consoles/xbox/__init__.py` (`build_env`), `consoles/pc/guides/x86.md`, `consoles/xbox/guides/xbox.md`,
   `docs/GUIDE.md`, `docs/VISUAL-CPP.md`, `tests/test_real_visualcpp.py:197`, `projects/demo-pc/build.py:15-34`,
   `projects/demo-xbox/build.py:24-26`, and ROADMAP.md (:301, :800, :820). `git grep -n "1\.2\.0"` and
   `git grep -n "wibo can't"` find them. Leave the demo builds as they are, apart from a comment that's now untrue.

## What must keep working: every other console

wibo also runs CodeWarrior (GameCube, Wii, DS, PS2, PSP), SN's compilers (PS2, PSP), the Xbox 360's, and Visual C++ 6.0
to 2010. A new wibo can change any of them, so before the PR:

- For every toolchain that runs through wibo (`requires = ["wibo"]` in toolchains.toml, and the `mwcc`, `mwccarm`,
  `msvc` and `msvc2005` packs), build its demo or its test's source with 1.2.0 and with the new wibo, and compare the
  objects (timestamps aside). A difference is a finding: stop and report it.
- The full suite on the Mac with every pack installed, not only the PC tests. Say in `PR.md` which toolchains were
  compared and which weren't installed.

## Tests to add

In `tests/test_ltcg.py`:

- Without tools: the linker's runner for each pack version and for own copies of 13.x, 14.x, 15.x, 16.x and 19.x, for a
  64-bit-hosted copy, and on Windows.
- Without tools: `test_a_harness_build_runs_each_file_through_its_own_runner_with_its_compilers_dll_folders` (fake wine
  and wibo) now expects 7.1's and 9.0's linkers under wibo, with no wine server asked for, and 2017's under wine.
- With the packs (skips without them): for each of 7.0, 7.1, 8.0, 8.0SP1, 9.0 and 9.0SP1, a /GL unit, its driver and
  `support.lib` link under wibo with `$DECOMPNET_WINE` unset, exit 0, and the function is in the map. This is what
  catches a later wibo that breaks one. Where wine is there too, the DLL is the same as wine's, timestamps aside.
- With the packs: 10.0 SP1's /GL link still goes to wine.
- The tests that skip without wine (`demo`, `pc_ltcg`, `test_a_small_function_keeps_its_code_...`) no longer need it for
  these versions: let them run without it.

CI has no Visual C++, so the tests with the packs run only on the Mac: say so in `PR.md`.

## The script

`repro/wibo-link-matrix.py`, in the briefs folder; it changes nothing outside `--out` and `--prefix`.
On the Mac 9 compilers took 2 hours 10 minutes; `--only 9.0SP1` does one. On the Mac, in csh:

    cd ~/tmp/decomp-PC/prs/85-wibo-next-release-links-visual-cpp-2002-to-2008
    script matrix.log python3 -I ~/tmp/decomp-PC/fix-briefs/repro/wibo-link-matrix.py --packs ~/tmp/pr413/toolchains/msvc --packs ~/tmp/pr413/toolchains/msvc2005 --wibo 1.2.0=/Users/risner/tmp/pr413/toolchains/wibo/wibo --wibo new=/PATH/TO/wibo-macos --cl new=/PATH/TO/wibo-macos --wine "/Applications/Wine Staging.app/Contents/Resources/wine/bin/wine" --prefix ~/tmp/wibo-prefix

## Not in this PR

- 2010's linker with /GL, and 2017's: wibo 1.3.0 lacks `EnumSystemLocalesEx` (brief 95, merged since) and `EventRegister` (brief 97). They stay on wine.
- Brief 78 (wibo fetched only when needed): the same area of `scratch.tool_args`. A harness project of 2002-2008 needs
  wibo for its linker exactly when it does for its compiler, so 78's rule still holds.

## Commit and PR

- Suggested title: `PC and Xbox games of 2002 to 2008 built with whole-program optimisation no longer need wine`.
- `PR.md` has the table from the released wibo, the comparison of the other consoles' compilers, and what wasn't tried.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
