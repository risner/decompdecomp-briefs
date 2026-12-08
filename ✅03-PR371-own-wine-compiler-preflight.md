# Fix 03: a user's own Visual C++ that runs through wine skips the wine check and the prefix setup

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

## Background

On Linux and macOS, Visual C++ 6.0-2010 run through wibo; 2015 and newer (and any 64-bit-hosted cl.exe) run through
wine. For the downloadable msvc2015 pack, decompdecomp checks for wine before download (`toolchains.runtime_error`
-> `wine.problem`) and creates its own wine prefix once at install (`wine.prepare`). Users can also set up their own
Visual C++ copies (the `visualcpp` kit); those that need wine are marked `runner="wine"`.

## Files

- `src/decompnet/consoles/pc/scratch.py`, `create()` (:2886-3106)
  - :2914 `own = compiler in own_versions(args or ())`
  - :2920-2926: the pack install check and `toolchains.runtime_error(pack)` run only `if not own`.
  - :2928 `ensure_ghidra(log)`, then Ghidra analyses the whole game (:2936) before the first build (:3055).
  - Note: `own` is reused as a dict at :2948; don't confuse the two.
- `src/decompnet/kits/visualcpp.py`: `compilers()` (:104-125) sets `runner` (:118): wine for c2.dll major >= 19 or a
  64-bit-hosted cl.exe (`_host_is_64bit`, :55-59).
- `src/decompnet/kits/__init__.py`: `OwnCompiler` (:33-50, `.runner`), `compilers(kids)` (:150-164).
- `src/decompnet/wine.py`: `problem()` (:86-103), `prefix()` (:106-114), `build_env()` (:117-137, already passes
  wine and the prefix for own wine-run copies), `prepare()` (:160-191).
- `src/decompnet/toolchains.py`: `runtime_error` (:336-350); `wine.prepare` is called only for packs marked `wine`
  at install (:689-694); `_link_local` (:518-536) records a kit copy (Setup) without any wine step.
- `src/decompnet/consoles/pc/project_template/tools/compile.py`: `wine_setup` (:43-56) exits with "this computer has
  no wine"; runs cl.exe with `WINEPREFIX` (:56, :139) and a 300 s timeout (`COMPILE_SECONDS`, :11).

## The problem

With a game whose compiler is the user's own wine-run copy (e.g. `own-19.29.30133`, or an x64 copy):
- no wine on the computer: the import runs Ghidra over the whole game (minutes) and only fails at the first build
  with compile.py's message;
- wine installed but no msvc2015 pack: nothing ever runs `wine.prepare`, so `$DECOMPNET_WINE_PREFIX` names a folder
  that doesn't exist. The first `ninja` runs several cl.exe at once, each starting wine on the empty prefix: they
  race wine's first-run setup, and on a slow computer can hit the 300 s compile timeout.

## What the fix should do

- In `create()`, when the chosen compiler is the user's own and its `OwnCompiler.runner == "wine"` (find it in
  `kits.compilers((KIT,))` by `version`), and wine is needed (`wine.needed()`):
  - call `wine.problem()` before `ensure_ghidra` and raise a ForkError with its text if it returns one;
  - call `wine.prepare(log=log)` once before the first build (turn its RuntimeError into a ForkError).
- Optionally, run the same check and `prepare` when a visualcpp copy with a wine runner is added in Setup
  (`toolchains._link_local` or the kit path that calls it), so the prefix exists before any import.
- The DLL loop in `create()` (:2984-2990) can choose an own copy for a DLL too; cover that case or say why not.
- Keep Windows unaffected (`wine.needed()` is False there).

## Tests to add

- With a fake own copy (`tests/test_kits.py` has `make_vc`; tests/test_pc.py imports it) whose runner is wine,
  `wine.find` monkeypatched to return None: `create()` raises the wine message before Ghidra is called (monkeypatch
  `ghidra.functions` / `ensure_ghidra` to fail the test if reached).
- With wine "present" (monkeypatched `problem` -> None) and `prepare` monkeypatched to record calls: prepare is
  called once.
- A wibo-run own copy: neither is called.
- `grep -n "runner" tests/test_pc*.py tests/test_wine.py tests/test_kits.py` for existing fixtures to reuse.

## Related PRs

PR 237 makes `tool_args` and configure.py work with only own copies (no pack), touches wine.py, and has a test that
calls `wine.prepare`; PR 281 adds real-copy tests (`tests/test_real_visualcpp.py`) that call `wine.problem` and
`wine.prepare`. Read both; build on their structure rather than duplicating it.
