# Fix 78: PC projects fetch and pass wibo only when a selected compiler needs it

Severity: medium (network download and an unnecessary dependency for a user whose only Visual C++ runs through wine).
Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0` (upstream/main on
2026-12-15). Branch: `fix/pc-wibo-only-when-needed`.

## Why

`scratch.tool_args` (`src/decompnet/consoles/pc/scratch.py:2893-2907`) builds the arguments for a PC project's
`tools/configure.py`. After listing the installed compiler packs, it unconditionally fetches wibo and adds `--wibo`
on every non-Windows host where wibo is supported (`:2904-2906`):

```python
    if toolchains.get("wibo").supported and sys.platform != "win32":
        toolchains.ensure("wibo", log=lambda *_: None)
        args += ["--wibo", str(toolchains.binary("wibo"))]
```

That is wrong for two cases:

- The `msvc2015` pack (Visual C++ 2017) has `wine = true` in `src/decompnet/toolchains.toml:1154`: its 32- and
  64-bit compilers run through wine on Linux and macOS, not wibo (`tools/configure.py:105-122` emits `--wine` for
  them). A user with only `msvc2015` installed still gets wibo downloaded when a project is created or configured,
  though no compile will invoke it.
- A compiler of the user's own whose `OwnCompiler.runner` is `"wine"` or `""` (`kits/visualcpp.py:194-200`: Visual
  C++ 2015+ and 64-bit-hosted `cl.exe` run through wine, older 32-bit ones through wibo). `own_compiler_args`
  (`scratch.py:2910-2913`) encodes that runner in `--own VERSION=RUNNER,CL[,INCLUDE...]`. An own-only project whose
  compiler runs through wine or natively still runs `toolchains.ensure("wibo")` and passes `--wibo` to
  `configure.py`, though `configure.py`'s `runner()` (`:111-113`) returns `--wine` or nothing for it.

On a computer without network access, or where wibo's host support is otherwise unavailable, this can fail or stall
the very first build for a compiler that will never use wibo. Brief 77 (PR #416, merged 2026-12-19) lets an own
compiler be used with no pack. It left this part alone: a user with only an own wine-run compiler still gets wibo.

## What this PR does

In `scratch.tool_args` (`src/decompnet/consoles/pc/scratch.py:2893-2907`), compute whether any selected compiler
actually needs wibo and gate the fetch and `--wibo` argument on it. `own` and the `raise` are on main already (brief
77); only `needs_wibo` and its use are new:

```python
    own = kits.compilers(kit_ids)
    packs = [p for p in reversed(MSVC_PACKS) if toolchains.installed(p) is not None]
    if not packs and not own:
        raise ForkError("PC games are built with Microsoft Visual C++, which is proprietary: install it in Setup "
                        "(Visual C++) if you accept that, then try again")
    args = [arg for p in packs for arg in ("--msvc", str(toolchains.path(p)))]
    needs_wibo = any(not toolchains.get(p).wine for p in packs) or any(c.runner == "wibo" for c in own)
    if needs_wibo and toolchains.get("wibo").supported and sys.platform != "win32":
        toolchains.ensure("wibo", log=lambda *_: None)
        args += ["--wibo", str(toolchains.binary("wibo"))]
    return [*args, *own_compiler_args(own)]
```

Notes:

- `Toolchain.wine` is the field `configure.py`'s environment (`WindowsPC.build_env`, `$DECOMPNET_WINE_PACKS`)
  uses too (`toolchains.py:72`): `msvc` and `msvc2005` are `False` (wibo), `msvc2015` is `True` (wine).
- A pack whose `wine` is true needs no wibo; a pack whose `wine` is false does. An own compiler needs wibo only when
  its `runner == "wibo"`; `"wine"` and `""` do not.
- Keep `toolchains.get("wibo").supported and sys.platform != "win32"`: Windows runs the compilers itself, and no
  wibo is fetched where it can't run. On a host where wibo isn't supported, the condition remains false as today.

Update `tool_args`'s docstring (`:2893-2898`) with one sentence saying wibo is fetched and passed only when an
installed pack or own compiler runs through it, not for wine-run or native compilers. No user-facing docs need a
change: `docs/VISUAL-CPP.md:31-34,66-68` already describes which compilers run through wibo and which through wine.

## What must keep working

- An installed `msvc` or `msvc2005` pack still causes `toolchains.ensure("wibo")` and `--wibo <path>` off Windows.
- An own compiler with `runner == "wibo"` still causes wibo to be fetched and passed, even if no installed pack
  needs it (or no pack is installed).
- `msvc2015`-only and own wine/none-only configurations pass no `--wibo` and call no `toolchains.ensure`.
- On Windows (`sys.platform == "win32"`), no wibo is fetched or passed, as today.
- `configure.py`'s `runner()` and `compile.py` are unchanged; a compiler that needs wibo still receives
  `--wrapper <wibo>` through the `--wibo` argument when `needs_wibo` is true, and no selected compiler reads the
  argument when it is absent.

## Tests

Add unit tests to `tests/test_pc.py`, near the existing `tool_args` test
(`test_a_game_whose_visual_cpp_is_not_installed_says_which_pack_to_install`, `:2023-2066`, whose wibo stand-in is at
`:2037-2038`). These need no real compiler, Ghidra or wine. Use a monkeypatched `sys.platform` of `"linux"` for the
off-Windows branch so the test behaves the same on every CI host, and monkeypatch `toolchains.get` so `wibo` reports
`supported = True` while other toolchains keep their real entries:

1. **A wine-only pack needs no wibo** — create fake installed `msvc2015` and `winsdk-10.0.17763` directories with
   `toolchains.MANIFEST` files (as `:2047-2051` does), set `DECOMPNET_TOOLCHAINS` to the temp folder, and make
   `toolchains.ensure` and `toolchains.binary` fail the test if called. Call `scratch_pe.tool_args()` and assert it
   is `["--msvc", str(tmp_path / "toolchains" / "msvc2015")]`. Before this change it calls `ensure("wibo")` and
   fails.

2. **An own wine compiler adds no wibo** — in the same setup, with the fake `msvc2015` pack and again with no pack,
   install one own copy whose compiler has `runner == "wine"` (for example `make_vc(tmp_path / "vc", "19.44.35229.0",
   "VC/bin/Hostx64/x64")`, then `toolchains.install("visualcpp", ...)`), and call
   `scratch_pe.tool_args(("visualcpp",))`. Make `ensure`/`binary` fail if called; assert no `--wibo` in the arguments,
   the `--msvc` argument there only with the pack, and `own_versions(args)` contains `own-19.44.35229-x64`. This
   catches a gate that checks only the packs and forgets own runners.

3. **A compiler that needs wibo still gets it** — create a fake installed `msvc2005` directory and manifest (its
   `wine` is `False`), monkeypatch `ensure` to record the call and return a dummy path, and `binary("wibo")` to return
   `Path("/x/wibo")`. Assert `tool_args()` contains `["--wibo", "/x/wibo"]` and `ensure` was called once. Also include
   an own `runner == "wibo"` compiler (an old x86 copy, e.g. `make_vc(..., "15.0.30411.1")` with its default x86
   layout) and assert it adds `--wibo` when it is the only selected compiler, with no pack installed. This guards
   against simply deleting the wibo block rather than gating it.

Run `uv run pytest tests/test_pc.py -q` first, then ruff and the full suite, as 00-README.md says. Brief 74's full
real-compiler test does not test itself; don't add a real wibo download to these unit tests.

## Tests that skip on Windows because they ask for wibo

Found on 2026-12-23 while testing brief 89 on Windows; tests only. wibo has no Windows build, and Windows runs the compilers itself, so a test
that requires `toolchains.installed("wibo")` skips there even with every compiler installed. Three do:

| Where | What it skips on Windows |
|---|---|
| `tests/test_ds.py`, `ds_demo` | `test_autopilot_refuses_a_project_with_no_assembly_and_writes_no_macros` |
| `tests/test_xbox.py`, `demo` | the tests that use the Xbox demo |
| `tests/test_ltcg.py`, `_pc_ltcg_ready` | the PC demo with whole-program optimisation. It has a Windows case for wine, but wibo stops it first |

`_missing` in `tests/test_consoles.py` had the same mistake. Brief 89's PR fixes it: start after that merges, or make that fix here too.

- One helper that says whether wibo is needed here and missing, used by all four. `tests/test_gc.py` and `tests/test_pc.py` write the condition out
  already: off Windows, where wibo is supported, and it isn't installed.
- Leave the PS2 and PSP tests that ask for wibo (`test_ps2.py`, `test_psp.py`, `test_dwarf1.py`): their compilers have no Windows part in
  `toolchains.toml`. Leave `demo` in `test_ltcg.py`, which also needs wine.
- Test the helper without a compiler, with Windows and Linux stood in for.
- Then run the three files on Windows with the compilers installed (the user can). The Xbox and whole-program tests have probably never run there, so
  they may fail for real reasons. Report those to the user; don't fix them in this PR.

## Commit and PR

- Branch `fix/pc-wibo-only-when-needed` from `upstream/main` (`a7b46a0` or later).
- Suggested title: `PC projects no longer download wibo when their compiler doesn't use it`.
- `COMMIT.txt`'s body: wibo was fetched and passed for every PC import off Windows, including wine-run Visual C++
  2017 and own wine/native compilers; it is now fetched only for wibo-run packs or own compilers.
- `PR.md`: what changes for a wine-only or own-only setup; the `tool_args` diff and docstring; the three tests with
  their before/after behavior; "Not in this PR" says other consoles' wibo setup is unchanged.
- No `Co-authored-by:` line.
