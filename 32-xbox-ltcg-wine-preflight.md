# Fix 32: an Xbox game built with link-time code generation needs wine, and nothing says so before an agent's harness build fails

Severity: low to medium (when the user hears it, and what they're told: nothing is built wrong). Read 00-README.md
first for setup, tests and the deliverable. Line numbers here are at `906cf90` (main on 2026-12-04). Paths are under
`src/decompnet/consoles/pc/project_template/` unless they start with `src/` or `tests/`. Brief 03 is the same two
checks for a compiler of the user's own; its fix isn't merged (`prs/03-own-wine-compiler-preflight/fix-03.diff`):
build on it rather than beside it.

## Background

- An Xbox game built with link-time code generation (/GL, /LTCG) has its units built in harness mode: the unit, a
  driver and stand-ins, compiled with /GL and linked into a DLL by Visual C++'s own linker. On Linux and macOS the
  linker runs through wine, which wibo can't run; lib.exe makes support.lib through wine too (`tools/ltcg.py`:
  `link` :197-223, `support` :173-189, `write_rules` :113-164).
- A unit is in harness mode once its driver defines `HarnessEntry` (`src/decompnet/forks/ltcg.py:58-63`). The import
  writes each driver with it commented out (`DRIVER`, :36-55), so the import's first build is plain units under wibo
  and needs no wine. Wine is first needed when an agent puts a `HarnessEntry` in, which the app tells it to do
  (`src/decompnet/app/forkengine.py:2461-2465`: `standins_for`, then `edit_file`; `src/decompnet/forks/standins.py:152`).
- What wine gets today for an Xbox project: `Xbox.build_env` (`src/decompnet/consoles/xbox/__init__.py:70-75`) gives
  its builds `$DECOMPNET_WINE` and `$DECOMPNET_WINE_PREFIX` wherever wine is (`wine.build_env(always=True)`), and
  nothing else. `wine.problem()` is reached only through `toolchains.runtime_error(pack)`
  (`src/decompnet/toolchains.py:336-350`), for a pack marked `wine` in toolchains.toml: only msvc2015 is.
  `wine.prepare()` runs only when such a pack is installed (:689-694). The Xbox's packs (`msvc`, `ghidra`) aren't
  marked, and `create()`'s one check before Ghidra is the pack's (`src/decompnet/consoles/pc/scratch.py:3051-3052`).
- Nothing written tells an Xbox user: `docs/GUIDE.md` says wine runs Visual C++ 2017 (:236, :260, :451), and its Xbox
  row (:202) says nothing of it.

## Files

- `src/decompnet/consoles/xbox/__init__.py`: `import_options` (:55-58), `build_env` (:70-75), `create_project`
  (:105-131): the user's `ltcg` (:110), the `plan` closure (:120-124), `pc.create` (:126-128).
- `src/decompnet/forks/ltcg.py`: `plan` (:84-101) takes LTCG from the user's choice, `$DECOMP_XBOX_LTCG`, or the call
  sites (`convention.detect_functions`), and returns the manifest's `"ltcg"` and `prepare` (:66-81), which writes
  `LTCG = True` and the drivers.
- `src/decompnet/consoles/pc/scratch.py`, `create()` (:3012): `ensure_ghidra` (:3054), Ghidra (:3061-3062),
  `plan(pe, functions)` (:3072), `plan["prepare"]` (:3176-3177), the first build (:3181, :3187), the manifest
  (:3192-3199; `**plan.get("manifest", {})` at :3198). Nothing is written under `root` before :3072.
- `tools/ltcg.py`: a unit's rules only once its driver defines `HarnessEntry` (:136-137): `ltcg_support` (:142-144),
  `ltcg_link` (:155-157). `_run` (:167-170) has no timeout; `link` has `LINK_SECONDS` (:79).
- `tools/compile.py`: `wine_setup` (:43-56; its message :49-51), `keep_wine_server` (:28-40).
- `src/decompnet/wine.py`: `problem` (:85-102, with `install_steps` :72-82), `build_env` (:116-139), `prepare`
  (:162-191).
- `src/decompnet/consoles/pc/__init__.py`: `build_env` (:171-178), `on_start` (:179).
- Tests: `tests/test_ltcg.py`: `template_ltcg` (:41), `test_a_unit_joins_harness_mode_once_its_driver_defines_harness_entry`
  (:184-195), `test_an_xbox_build_is_given_wine_where_it_is_and_a_pc_build_only_when_a_pack_needs_it` (:352-374),
  the `demo` and `project` fixtures (:283-305), the import tests (:307, :438).

## The problem

On Linux and macOS, for an Xbox game that was built with link-time code generation:

- **No wine.** The import goes through: Ghidra, the first build, the rebuild check. The first unit an agent gives a
  `HarnessEntry` fails to build: `ltcg.py link` and `support` call `wine_setup`, which exits with "compile.py: Visual
  C++ 2015 and newer, and the linker of link-time code generation (/GL, /LTCG), run through wine on Linux and macOS,
  and this computer has no wine: decompdecomp's Compilers & tools says how to get it". For an Xbox user the last
  clause leads nowhere: Compilers & tools says how to get wine only for a pack marked `wine`, and the Xbox's aren't.
  Every harness build after fails the same way, each after the agent has written a driver and stand-ins for the unit.
- **Wine, but no pack marked `wine` ever installed** (someone who decompiles Xbox games only): nothing made the app's
  prefix, and `build_env` names it all the same. The first harness build runs wine's first run (wineboot) inside
  `support`'s lib.exe (`_run`: no timeout, nothing in the log) rather than in `wine.prepare` (its own timeout, and a
  line in the log). The same for a project restored or moved to such a computer.
- Windows runs the linker itself (`tools/ltcg.py:185`, :204): untouched.

Checked here (macOS arm64, 2026-12-05), by running the pieces without a game: `toolchains.runtime_error("msvc")` and
`("ghidra")` are None; with no wine, the template's `ltcg.link(...)` exits with the message above, and
`ltcg.support(...)` compiles its 17 stubs, then exits with it; `has_entry` of the skeleton is False; with a scratch
toolchains folder and wine installed, `Xbox.build_env()` names a `<folder>/.wine` that doesn't exist. The first run
inside a build does work: the suite's `demo` fixture gives a fresh `$DECOMPNET_WINE_PREFIX` on every run (never
prepared) and the LTCG tests pass with it here. Not run: an import on a computer with no wine.

## What the fix should do

- **Say it when the game is known to be LTCG, with `wine.problem()`'s text** (it has the install steps), before any
  harness build can:
  - the user said so (`ltcg="on"`, or `$DECOMP_XBOX_LTCG=1`): `create_project` knows before `pc.create` runs. Check
    there, before Ghidra is installed or run, as brief 03's fix does before `ensure_ghidra`.
  - detected: the `plan` closure's result says so (`chosen["manifest"]["ltcg"]`), after Ghidra. Check there: nothing
    is under `root` yet (:3072).
  - Refuse the import, as brief 03's fix and a wine pack's download do: without wine the harness, the reason an LTCG
    project exists, can't build, and the sentence tells the user what to do. If you'd rather the plain builds stay
    available (units without a driver match leaf functions) and wine be installed later, carry on instead, but then
    the sentence has to reach the user from the project, not only from the import's log. Say which, and why.
- **Make the prefix once** when wine is there: `wine.prepare(log=log)`, as a wine pack's install does, so no build
  runs wineboot. Brief 03's fix has the same two steps in `scratch.check_wine`: one helper for both (in `wine.py`),
  not a second copy. A test's own prefix (`$DECOMPNET_WINE_PREFIX`: the `demo` fixture) stays its own (`wine.prefix`).
- **Existing projects**: the manifest says `"ltcg": true` (`.decomp.wtf.json`, `scratch.py:3198`). At start
  (`WindowsPC.on_start`, or a `Xbox` method of its own), say the same once, where the user reads a project's news, and
  make the prefix there too. No analysis step: nothing in functions.json changes.
- **The tools' sentence** (`compile.py:49-51`) is true for a PC project and not for an Xbox one. If you change it,
  it's a `tools_version` change: say so in the PR. If the app says it at import and at start, it may be enough to
  leave the tools alone: say why.
- **`docs/GUIDE.md`**: the Xbox row (:202) and the wine sentences (:236, :260) say link-time code generation's
  linker runs through wine too.
- Windows unaffected (`wine.needed()`).

## Tests to add

In `tests/test_ltcg.py`. The import tests on the demo (`project`, :298-305) need the packs, wine, Ghidra and objdiff
and skip without them; the rest can run anywhere:

- `Xbox.create_project` with `ltcg="on"`, `wine.find` monkeypatched to None, and `ensure_ghidra` (and Ghidra) made
  to fail the test if reached, as `tests/test_pc.py`'s `_own_copy_import` does for brief 03: the import raises
  `wine.problem()`'s sentence before Ghidra, and nothing is under the project's folder. (`tests/test_xbox.py:110`
  has `_tiny_xbe`.)
- Detected: with the detection (`convention.detect_functions`, or `$DECOMP_XBOX_LTCG=1`) saying LTCG and the import
  stopped before its first build: the same sentence.
- Wine "present" (`wine.problem` -> None) and `prepare` monkeypatched to record: called once, before the first build.
- A game the user said wasn't built with it (`ltcg="off"`), and one the detection clears: neither is called.
- `wine.needed` False (Windows): nothing.
- An old project: the manifest's `"ltcg": true` at start says it and makes the prefix; without it, nothing.
- On the demo (skips without the packs): the import's log has nothing to say when wine is there, and its prefix was
  prepared (`$DECOMPNET_WINE_PREFIX` of the test's own).

## Related

- Brief 03 (`prs/03-own-wine-compiler-preflight/`): `scratch.check_wine`, `wine_compilers`, `dll_own`, called in
  `create()` before `ensure_ghidra`. The Xbox console goes through that `create` too (`create_project` calls it).
- Brief 24 (harness compiles' runner and DLL folders): the same `tools/ltcg.py`, latent.
- PR 185 (closed, not merged) had "incremental harness builds". PR 220, 302, 342 and 343 changed the PC analysis
  around code sections; nothing of LTCG.
