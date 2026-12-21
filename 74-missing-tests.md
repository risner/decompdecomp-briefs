# Fix 74: tests for PC projects built with the user's own x64 Visual C++ alone

Severity: tests only, medium: guards the own-compiler-only import (brief 77) and wibo gating (brief 78) against
regressions. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0`
(upstream/main on 2026-12-15). Branch: `test/pc-own-x64-tests`. Start from `upstream/main` **after brief 78 has
merged**; these tests depend on it and on brief 77, which merged on 2026-12-19 (PR #416). Do not change production
code in this PR.

## Why

Briefs 77 and 78 let a PC project configure, import and build with nothing but the user's own Visual C++ copies: no
downloadable `msvc*` pack, and no wibo download unless a selected compiler runs through wibo. Each brief adds tests
for its own change, but nothing on main covers the combination a user with only their own 64-bit compiler actually
runs: an x64 game, an own x64 copy, no pack, no wibo, from import through matching, rebuild and reimport. A later
change to compiler selection, `tool_args` or the project's build can break that path for those users while every
existing test still passes, because every existing end-to-end x64 test uses the downloadable pack.

## Verify first, on main

Before writing any test, check on `upstream/main` (with 77 and 78 merged) what is and isn't covered, and whether the
own-compiler-only path still has a bug like the ones 77 and 78 fixed. Report what you find in `PR.md`; if a claim
below doesn't hold, say which and adjust (or drop) that part.

- **Coverage.** Read the tests that come closest and confirm each gap:
  - `tests/test_pc.py:5875-5889`, `test_a_64_bit_game_reaches_the_users_own_x64_copy`: registers an own x64 copy
    and checks that `describe` and `program_compilers` select it. Claimed gap: it doesn't check the program's
    `pack_version`, `blockers()`, `cannot_match()`, or the exact compiler id in the first row.
  - `tests/test_pc.py:2023-2066`, `test_a_game_whose_visual_cpp_is_not_installed_says_which_pack_to_install`: the
    `tool_args` test. Claimed gap: nothing calls `tool_args` with only an own, wine-run x64 copy and checks that
    neither `--msvc` nor `--wibo` is passed and nothing is downloaded. Brief 77's PR added most of this:
    `test_own_compilers_alone_need_no_downloaded_pack` checks an own wine-run x64 copy with no pack. But it makes wibo
    unsupported, so it would pass even if wibo were fetched for nothing. Check whether 78's own tests close that.
  - `tests/test_pc.py:5667`, `test_the_features_agents_use_work_on_a_64_bit_game`: claimed to use the `msvc2015`
    pack's `14.16-x64` compiler on the demo game, not an own copy.
  - `tests/test_real_visualcpp.py`: claimed to build a sample with a real copy and check compiler selection only, with
    no import, match or reimport.
- **Behaviour.** Probe the path directly, without writing a test yet: in a temp `DECOMPNET_TOOLCHAINS`, register one
  own x64 copy (no pack), then call `scratch_pe.tool_args(("visualcpp",))` with `sys.platform` set to `"linux"` and
  wibo reported as supported (see "What this PR does", 1). It should return arguments with no `--msvc` and no
  `--wibo`, and call no `toolchains.ensure`. If it raises, passes `--msvc`/`--wibo`, or downloads anything, that's a
  production bug, not a missing test: stop and tell the user what you saw, with file and line, before going on.
- **Other places that pick a compiler.** Look for any other caller that assumes a pack is installed or that wibo
  exists off Windows (search `consoles/pc/` and `projects/pc/tools/` for `msvc`, `wibo` and `toolchains.ensure`).
  List what you checked in `PR.md`, and report anything that still requires a pack or wibo for an own wine-run copy.

## What this PR does

### 1. Extend the own-wine-compiler unit test (`tests/test_pc.py`)

Extend brief 77's `test_own_compilers_alone_need_no_downloaded_pack` rather than adding a second test. It already sets
up the copy and checks that there's no `--msvc`. What it lacks is a computer where wibo is supported. If brief 78's
tests already cover an own copy with no pack there, drop this part and say so in `PR.md`. It needs no real compiler,
Ghidra or wine, and should come to this:

- Set `DECOMPNET_TOOLCHAINS` to `tmp_path / "toolchains"`.
- Install one own x64 copy with `make_vc(tmp_path / "vc", "19.36.32532.0", "VC/bin/Hostx64/x64")` and
  `toolchains.install("visualcpp", folder=copy, accept_license=True, log=lambda *_: None)`. Check in
  `kits/visualcpp.py:179-200` what version and runner that gives; the brief expects `own-19.36.32532-x64` and
  runner `wine`. Use whatever the code really produces in the assertions below.
- Monkeypatch `sys.platform` to `"linux"` and patch `toolchains.get` so `"wibo"` reports `supported = True` while
  every other id returns the real `toolchains.get(id)`. Then the test behaves the same, and catches the same bug, on
  every CI host, instead of passing silently on Windows or a host without wibo support. It follows the stand-in
  pattern at `tests/test_pc.py:2037-2038`.
- Monkeypatch `toolchains.ensure` to fail the test if called, e.g.
  `lambda *a, **k: pytest.fail("an own wine compiler needs no download")`.
- Call `args = scratch_pe.tool_args(("visualcpp",))` and assert:
  - `"--msvc" not in args` and `"--wibo" not in args`;
  - `scratch_pe.own_versions(args) == {"own-19.36.32532-x64"}` (or the version the code gives);
  - `toolchains.ensure` was never reached.

With brief 77 but without 78, it should fail because `tool_args` calls `ensure("wibo")` (brief 78's bug). With both it
passes. Confirm the failure on a scratch branch from before 78 merged, and report what you saw.

### 2. Add the missing assertions to the existing x64 own-copy test

In `tests/test_pc.py:5875-5889`, `test_a_64_bit_game_reaches_the_users_own_x64_copy`, add after the existing checks
(for the copy that test already registers, `19.29.30137.0`):

```python
assert built.pack_version == "own-19.29.30137-x64"
assert built.blockers() == [] and built.cannot_match() == []
assert rows[0][0] == "MSVC/own-19.29.30137-x64"
```

(`rows` is already assigned at line 5888 from `scratch_pe.program_compilers(data)`.) Check that `built` is in scope
or how to get it there; don't add a second, near-identical selection test.

### 3. Add one isolated real own-x64 end-to-end test

Put this in a new `tests/test_pc_own_x64.py`, or extend `tests/test_real_visualcpp.py` if you can reuse its helpers
cleanly. Either way, it must meet these requirements.

**Gating and discovery, at test runtime:**

- Use the existing real-copy opt-in `DECOMPNET_REAL_VC` (`tests/test_real_visualcpp.py:38-40, 72-93`) or an equally
  explicit opt-in. Don't work out which copies exist, or whether the test can run, at module import or collection
  time from the user's real toolchains: conftest and temp env changes happen after collection, so reading the user's
  setup then makes the test skip or run unpredictably. Do it inside the test or a fixture.
- Skip with a clear reason when there is no real x64 compiler copy, no `link.exe` beside it, no usable Ghidra
  (`ghidra.available()` and its JDK), no `objdiff-cli`, or no wine where the build or link needs it. Run on Linux
  and macOS like `tests/test_real_visualcpp.py`; skip Windows unless you implement and verify the native path.

**Isolation (never touch the user's app or toolchains):**

- Before switching env, note the real toolchains root with `toolchains.root()`. Then point
  `DECOMPNET_TOOLCHAINS` at `tmp_path / "toolchains"` and `DECOMPNET_WINE_PREFIX` at `tmp_path / "wine"` (the
  `own_wine_prefix` fixture at `tests/test_pc.py:1589-1599` shows the pattern). Stop the wine prefix in teardown
  (`wine.stop(...)`).
- Install the chosen own copy into the temp toolchains root with
  `toolchains.install("visualcpp", folder=copy_folder, accept_license=True, log=...)`. Don't install any `msvc`,
  `msvc2005` or `msvc2015` pack, and don't copy the copy's binaries.
- The pipeline still needs Ghidra and `objdiff-cli` (and a pinned JDK if the host has none suitable). Make those
  installed tools visible from the temp root without writing into the user's root and without copying gigabytes:
  for example, copy each needed tool's small manifest into the temp root and symlink its contents. Skip if a needed
  tool isn't installed. Don't let `toolchains.ensure` download a compiler pack or wibo during the test: wrap it so a
  call for `wibo` or any `msvc*` pack fails the test. A copy whose runner is `"wibo"` legitimately needs wibo; only
  then allow wibo, and keep the no-wibo check for wine-run copies.

**Building the fixture program:**

- Compile with the copy's own runner from `kits.OwnCompiler.runner`: `"wine"` uses `wine.find()` with the temp
  prefix (`wine.prepare`, `wine.environment`); `"wibo"` uses wibo; `""` runs it directly. Don't assume wine for
  every copy: older x64 cross compilers run through wibo, and the project's own build follows the runner.
- Put the compiler's DLL folders on `WINEPATH`/the environment as `compile.py`'s `_dll_dirs` and
  `tests/test_real_visualcpp.py:185-193` do (2015-era and cross compilers need their `mspdb*.dll` beside them).
  Reuse `test_real_visualcpp.py`'s `dll_dirs`/`windows` helpers, or the project's own `compile.py`, if cleaner.
- Link with the copy's own `link.exe` beside `cl.exe` (through its runner, with the same DLL folders and temp
  prefix): `/NODEFAULTLIB /ENTRY:start /SUBSYSTEM:CONSOLE /FIXED /OPT:NOREF /MACHINE:X64 /MAP:fixture.map
  /OUT:fixture.exe fixture.obj`. `/FIXED` avoids relocation surprises, `/MAP` gives the symbol addresses, and the
  copy's own linker puts that compiler's build in the Rich header, so the import selects the own copy. Use
  `limits.capped(...)` and a timeout, and assert each command exits 0. Skip if the copy has no `link.exe`.
- Build a small C fixture whose functions survive optimisation, all `__declspec(noinline)`. For example: a global
  `int counts[8]`; `clamp(v, hi)` returning `v > hi ? hi : v`; `fill(n)`, a loop that stores `clamp(i * 3, 10)` into
  `counts[i]`; and `start()` calling `fill(8)` and returning `counts[7]`. Parse `fixture.map` and assert the three
  function symbols and `counts` are there. Keep the fixture's symbol names, and the names the project will give
  them, in one table at the top of the file, so the assertions below read from it.

**Exercising the whole project:**

- `scratch.game_info(exe)` says `target == "x64"` and `compiler == copy.version`.
- Import with `RomNetwork(tmp_path / "app.db", tmp_path / "projects")` and
  `net.import_rom(exe, confirmed=True, log=logs.append)`. Assert:
  - the project's `tools/configure.py` (or `.decomp.wtf.json`'s setup arguments) names the own compiler and has no
    `--msvc`, and the build used the own compiler;
  - the imported function names are exactly the ones in the table;
  - `net.overview(slug)["rebuild"]["identical"]` is true.
- Through `net.local_agent`, edit `include/common.h` to declare the three functions and `extern int counts[8]`
  (renaming the imported symbols to the table's names), submit wrong C for `clamp` (returning `v < hi ? hi : v`) and
  assert it doesn't match, then submit the right C for every function and assert each matches and none is left
  unmatched.
- Assert `net.forks.check_rom(slug, log=lambda *_: None)["identical"]`. Submit a polished `clamp` with a comment
  through `net.readability.submit(...)` and assert `"readable now"` and another identical rebuild. Then reimport with
  `net.forks.reimport(slug, root / "orig/fixture.exe", log=lambda *_: None)` and assert the result starts with
  `"the new analysis changed nothing"` and every function stays matched.

The test has to run cleanly on a machine with no compiler pack, and no wibo when the chosen copy runs through wine;
use the copy's real runner; and leave no wine server or toolchain install behind.

## Files and tests not to change

- Only `tests/test_pc.py` and the new or extended real-own-x64 test file. No production code, docs or
  `ROADMAP.md`: those belong to briefs 77 and 78.
- Don't add a test that builds from the project header without SDK headers: brief 77 specifies it
  (`test_a_compiler_without_sdk_headers_can_build_from_the_project_header`).
- Don't add a second x64 selection test beside `test_a_64_bit_game_reaches_the_users_own_x64_copy`.

## Tests and commands

- `uv run pytest tests/test_pc.py -q`: the new unit test and the extended selection test.
- `uv run pytest tests/test_real_visualcpp.py tests/test_pc_own_x64.py -q`: with `DECOMPNET_REAL_VC` pointing at a
  real x64 copy, at least one run on the development Mac or Linux where the full test isn't skipped; confirm the
  logs show the real compiler, Ghidra and objdiff ran, and the import, match, polish and reimport passed. Without
  `DECOMPNET_REAL_VC`, confirm the file skips cleanly.
- Confirm the unit test fails on main with 77 but not 78 (a scratch branch from before 78 merged); report the failure
  you saw in `PR.md`.
- `uv run ruff check src tests projects`, then the full suite and the logs as 00-README.md says.

## Commit and PR

- Branch `test/pc-own-x64-tests` from `upstream/main` with brief 78 already merged.
- Suggested title: `Test PC projects built with the user's own x64 Visual C++ alone`.
- `COMMIT.txt`'s body: users with only their own x64 Visual C++ depend on a path no test covered end to end; this
  adds the own-wine/no-pack/no-wibo unit test, the missing selection assertions in the existing x64 own-copy test,
  and an isolated real own-x64 end-to-end test (import, wrong C rejected, matches, rebuild, polish, reimport).
- `PR.md`: what the "Verify first" checks found on main (coverage gaps confirmed, and no remaining own-only bug, or
  what was reported); what coverage this adds; the commands and logs; that no production code changes. "Not in this
  PR" names briefs 77 and 78 as prerequisites.
- No `Co-authored-by:` line.
