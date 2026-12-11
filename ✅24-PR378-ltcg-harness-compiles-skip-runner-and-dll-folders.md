# Fix 24: LTCG harness compiles ignore the file's runner and its compiler's DLL folders

Severity: low, and latent: no project reaches it today (see "Who it reaches"). Read 00-README.md first for setup,
tests and the deliverable. Needs brief 09's PR merged first: it adds `_with_dll_dirs` to `tools/compile.py`. Line
numbers here are at `906f7bc` (main on 2026-12-02); `tools/compile.py`'s and `tests/test_kits.py`'s are with brief
09's `fix-09-3.diff` applied. Paths below are under `src/decompnet/consoles/pc/project_template/` unless they start
with `src/` or `tests/`.

## The problem

A plain unit compiles through `tools/compile.py`. configure.py gives it the version's runner (`runner`,
`tools/configure.py:105-...`: nothing on Windows; else wibo, or `--wine` for 2015 and newer, a pack in
`$DECOMPNET_WINE_PACKS`, or an own copy marked wine), and compile.py adds the compiler's DLL folders (`_dll_dirs`,
`tools/compile.py:66-96`; `_with_dll_dirs`, :106-112: WINEPATH, or PATH on Windows).

A unit in harness mode (`tools/ltcg.py`) runs the compiler itself, with neither:

- The `ltcg_cc` rule (`tools/ltcg.py:120-121`) puts wibo in front of cl.exe on Linux and macOS whatever the
  version's runner is. A version that runs through wine would run under wibo, which can't run it.
- `support()` (`tools/ltcg.py:173-189`) does the same for support.lib's compiles (:177, :182).
- Neither sets the DLL folders. A cross-hosted cl.exe (`bin/x86_amd64`, `bin/Hostx86/x64`), or a 2005-2013 cl.exe
  whose mspdb*.dll is only in `Common7/IDE`, can't load mspdb*.dll: under wibo or wine with no WINEPATH, or on
  Windows with no PATH.
- lib.exe (:185-189) and link.exe (`link`, :197-207) run through wine with `wine_setup`'s environment, also
  without those folders. Whether a 2005-2013 or 2017 link.exe or lib.exe needs mspdb*.dll to make a DLL with a
  map (no /DEBUG) is unverified: check it with a real copy.
- configure.py's `compiler_of` (`tools/configure.py:189-191`) gives `write_rules` (:193-195) the cl.exe, header
  folders and flags, not the runner.

## Who it reaches

- Harness mode is on only in LTCG projects (`LTCG = True`, `tools/configure.py:34`), and only an Xbox import makes
  one (`src/decompnet/consoles/xbox/__init__.py:55`, `src/decompnet/forks/ltcg.py`). A PC game built mostly with
  /GL is refused (`src/decompnet/consoles/pc/scratch.py:466-470`).
- An Xbox project's compilers are Visual C++ 7.0 and 7.1 (`src/decompnet/consoles/xbox/__init__.py:47-48`) and the
  user's XDK's own (`src/decompnet/kits/xdk.py`, `xbox/bin/vc7` or `vc71`). All are 32-bit and run by wibo, and
  `set_file_compiler_by_hand` (`src/decompnet/app/forkengine.py:4500-4511`) refuses any other compiler.
- So no project hits this today. It would once harness mode is offered for PC games, or once an Xbox project can
  choose another compiler.

Decide first whether to fix it now or wait for one of those. If waiting, post it as an issue rather than a PR.

## What a fix should do

- Give harness compiles the same runner and DLL folders a plain compile gets. Two ways; pick one and say why:
  1. Run `ltcg_cc` through `tools/compile.py` with `$runner`, as the `cl` rule does (`tools/configure.py:175-176`).
     Check first what compile.py does after the compile (names.py renames symbols): harness objects are linked
     into a DLL whose map `tools/dll2coff.py` reads, so renamed symbols must still be what dll2coff and the
     driver's stand-ins expect.
  2. Pass the runner from configure.py to `write_rules` (have `compiler_of` return it), and add an `ltcg.py cc`
     step that runs cl.exe with it and with `compiler_runner._with_dll_dirs(env, compiler_runner._dll_dirs(cl))`
     (ltcg.py already imports compile.py as `compiler_runner`, :44). A ninja rule can't set environment variables
     on every platform, which is why a step is needed.
- `support()`: the same runner and folders for its cl.exe; for lib.exe, add the folders to `wine_setup`'s
  environment, and to PATH on Windows.
- `link()`: the same for link.exe, if the check above shows it needs them.
- Today's projects build the same: a 7.0/7.1 unit still compiles under wibo with no extra folders. A changed
  `ltcg_cc` command line makes ninja rebuild every harness object once; say so in the PR.

## Tests

In `tests/test_ltcg.py`. No test calls `write_rules` yet (the project tests from :198 on only read configure.py's
text). It takes a ninja writer, so a test can pass `ninja_syntax.Writer` over a `io.StringIO` and read the rules
and builds it writes; `template_ltcg` (:41) is the template's ltcg.py, as the tests near :184 use it.

- a unit whose version runs through wine gets a harness compile that runs through wine, not wibo;
- a harness compile with a cross-hosted cl.exe gets its mspdb*.dll folder on WINEPATH, and on PATH on Windows
  (`_with_dll_dirs`'s `platform` argument; the folder layout of `test_a_cross_hosted_cl_puts_its_mspdb_folder_and_common7_on_the_path`,
  `tests/test_kits.py:233`);
- a 7.1 unit's harness compile is unchanged (wibo, no extra folders).

A real end-to-end compile can be added gated on an environment variable, as
`test_a_pre_2015_x64_cross_compiles` (`tests/test_kits.py:267`) is.
