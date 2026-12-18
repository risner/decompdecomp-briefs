# Fix 77: a PC project configures and imports with the user's own Visual C++ alone

Severity: high for a user who brings their own Visual C++ copies and accepts none of the downloadable packs. Read
00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0` (upstream/main on
2026-12-15). Branch: `fix/pc-own-compilers-alone`.

## Why

decompdecomp takes two kinds of Visual C++: the downloadable packs (`msvc`, `msvc2005`, `msvc2015`) and the user's
own copies from Setup (`kits/visualcpp.py`, the `visualcpp` kit). A PC game whose build the packs don't have is
supposed to import and build with the user's own copy. But the import still assumes a pack is installed somewhere:

- `tool_args` (`src/decompnet/consoles/pc/scratch.py:2893-2907`) lists the installed compiler packs and refuses when
  none is installed at line 2900, before it looks at the user's copies (added at line 2907). With only an own copy
  installed, `scratch.create` fails at line 3315 before Ghidra runs:

  ```text
  ForkError: PC games are built with Microsoft Visual C++, which is proprietary: install it in Setup
  (Visual C++) if you accept that, then try again
  ```

  Installing Visual C++ because you already have your own copy and only need Microsoft's toolchain isn't an option
  for a user who declines the downloadable proprietary packs.

- `tools/configure.py` makes `--msvc` a required argument (`src/decompnet/consoles/pc/project_template/tools/configure.py:40`).
  A project whose compilers all come from `--own` has no `--msvc` folder to pass; the import gives it no `--msvc`
  once a pack is absent, so its first build would stop in argparse. A test already works around the gap with a dummy
  `--msvc` folder (`tests/test_real_visualcpp.py:157-160`: `pack = where / "no-pack"`).

- `tools/compile.py` makes `--include` required (`src/decompnet/consoles/pc/project_template/tools/compile.py:159`).
  A copy with no SDK header folders (for example a compiler folder decompdecomp found with no `Include` beside it)
  gives `--own VERSION=RUNNER,CL` with no includes (`own_compiler_args`, `scratch.py:2910-2913`); `configure.py`
  emits `compile.py` with no `--include`, and argparse fails before the compiler runs. The project's own `include/`
  is always passed as `/Iinclude` (`compile.py:131`); the extra `--include` arguments are only for the compiler's
  and SDK's headers and can be empty.

The docs already say a user's own copies build 32-bit and 64-bit games (`ROADMAP.md:42`, `docs/GUIDE.md:206,236-240`,
`docs/VISUAL-CPP.md:17-34`, `site/public/index.html:171`). The code paths above are what stops it working when no
pack is installed.

## What this PR does

### 1. Accept the user's own compilers without an installed pack

In `scratch.py`'s `tool_args(kit_ids=())` (`:2893-2907`):

- Compute `own = kits.compilers(kit_ids)` before the refusal.
- Raise the existing `ForkError` only when `not packs and not own`. Keep the wording for the truly empty case.
- Return `[*args, *own_compiler_args(own)]`, reusing the list already computed.

Do not change the wibo lines at `:2904-2906` in this PR. Fetching wibo only when a selected compiler needs it is
brief 78; until then an own-only configuration off Windows with wibo supported still fetches wibo, but the import no
longer refuses the user's copy and the build no longer needs a pack. Keep the two changes separate.

`WindowsPC.tool_args` (`src/decompnet/consoles/pc/__init__.py:165-168`) and the Xbox console's call to
`pc.tool_args(self.kits)` (`src/decompnet/consoles/xbox/__init__.py:84`) pass the kits they already have; no console
changes.

### 2. Make `configure.py --msvc` optional

In `tools/configure.py`:

- Line 40: change `required=True` to `default=[]` for `--msvc`, matching `--own` at line 44. Update the usage in
  the module docstring at line 4 to show `[--msvc DIR ...]` (the compiler may come from `--own` alone).
- `msvc()` already consults `OWN` first (`:82-83`) and only searches `args.msvc` for a version that isn't an `--own`
  compiler (`:84-89`). When `args.msvc` is empty and a version is missing, line 88 currently formats an empty
  `' or '.join(args.msvc)`. Make the error name the empty case, e.g. `Visual C++ {version} isn't in any --msvc
  folder (none was given)`, so a project with a mismatched `MSVC_VERSION` or `file_compilers.json` still gets a
  usable sentence. Keep the existing message for non-empty `args.msvc`.
- `pack_of()` (`:99-102`) is only called for a version not in `OWN`; it already returns `None` when `args.msvc` is
  empty. `runner()` handles `OWN` before consulting `pack_of` (`:111-117`), so an `--own` compiler with runner
  `wine` or `none` never needs `--msvc`.

### 3. Make `compile.py --include` optional

In `tools/compile.py:159`, change `--include` from `required=True` to `default=[]` with the existing `append`
action. `compile_file` (`:117-123`) already accepts an empty `includes` list and keeps `/Iinclude` at line 131.
This also covers harness mode (`tools/ltcg.py` uses `compile_file`).

### 4. Fix the generated project's README instruction

`scratch.create` writes the project README at `scratch.py:3470-3493`. Line 3476 currently tells every user to run
`python tools/configure.py {version} --msvc <Visual C++ folder> [--wibo <wibo>]`, even when the project was created
with `--own` and no packs. Change the line so it points at the exact arguments the import used (the manifest's
`setup` command in `.decomp.wtf.json` contains them) or shows both `--msvc` and `--own` forms, e.g.:

```text
2. `python tools/configure.py {version} --msvc <Visual C++ folder> [--wibo <wibo>]`, then `ninja` (with the
   arguments recorded in `.decomp.wtf.json`'s `setup` when the project uses your own Visual C++ instead).
```

Keep the wine sentence below it. Do not rewrite the other docs: they already describe own x86/x64 copies.

## What must keep working

- A project with installed packs: `tool_args` returns the same `--msvc` arguments in the same order (newest pack
  first, so an older `configure.py` keeps only the last as at `:2895-2896`), plus the same `--own` arguments.
- With neither packs nor own copies, `tool_args` raises the same `ForkError`.
- `configure.py` with one or more `--msvc` folders, and with mixed `--msvc` and `--own` compilers, writes the same
  `build.ninja` as before.
- `compile.py` with one or more `--include` arguments passes them in the same order after `/Iinclude`.
- Xbox's import (`consoles/xbox/__init__.py`) passes `pc.tool_args(("xdk",))`; a user with only an XDK copy and no
  PC pack now gets past the pack check too, which is the intended shape of the same fix.

## Tests

Add these to `tests/test_pc.py` (or extend the named existing tests). They need no real compiler, Ghidra or wine.

1. **Tool arguments with own compilers alone** — add
   `test_own_compilers_alone_need_no_downloaded_pack`. Set `DECOMPNET_TOOLCHAINS` to a temp directory, install one
   make_vc copy (use `make_vc(tmp_path, "19.44.35229.0", "VC/bin/Hostx64/x64")` for the x64 case or an x86 layout),
   and monkeypatch `toolchains.get` for `wibo` to report `supported = False` (the same stand-in as
   `test_pc.py:2037-2038`) so this test does not depend on brief 78 or download anything. Call
   `scratch_pe.tool_args(("visualcpp",))` and assert:
   - no `--msvc` argument is present,
   - `scratch_pe.own_versions(args) == {own.version}` (e.g. `own-19.44.35229-x64`),
   - `own_compiler_args` emitted the `--own` entry.
   Also, with a fresh temp toolchains directory and no copy, assert `tool_args(("visualcpp",))` still raises the
   existing `ForkError` wording. This fails before the change on the first assertion with the "PC games are built
   with Microsoft Visual C++" error.

2. **`configure.py` without `--msvc`** — update
   `test_configure_names_each_of_two_own_copies_compilers_in_the_ninja_build` (`:5216-5239`) to drop the dummy
   `pack` and the `--msvc` argument from its `configure.py` call (keep the `--own` arguments for both copies). It
   already asserts each compiler's path and include folder appear in `build.ninja`, and it fails before the change
   with argparse's `the following arguments are required: --msvc`. If you prefer to leave that test untouched, add
   a sibling that configures one own compiler with no `--msvc`; don't do both.

3. **Compile without SDK headers** — add
   `test_a_compiler_without_sdk_headers_can_build_from_the_project_header`, using `_template_tool("compile")`
   (`:394`) as the PR did. Change into `tmp_path`, set `sys.argv` to `["compile.py", "--compiler", "cl.exe",
   "--config", "functions.json", "--source", "sample.c", "--output", "sample.obj", "--", "/c"]`, replace
   `compile_py.subprocess.run` with a recorder returning `CompletedProcess(command, 0)`, call `compile_py.main()`,
   and assert the first call is `["cl.exe", "/c", "/Iinclude", "/Fosample.obj", "sample.c"]` and a second call ran
   `names.py`. Before the change argparse exits 2 because `--include` is required. Check `compile_py`'s existing
   module-level imports under `_template_tool`; the PR's version used the module's own `subprocess` attribute.

Run `uv run pytest tests/test_pc.py tests/test_real_visualcpp.py -q` first, then ruff and the full suite as
00-README.md says. `test_real_visualcpp.py` skips without `DECOMPNET_REAL_VC`. The new full end-to-end own x64 test
is brief 74; do not duplicate it here.

## Commit and PR

- Branch `fix/pc-own-compilers-alone` from `upstream/main` (`a7b46a0` or later).
- Suggested title: `PC projects build with the user's own Visual C++ alone`.
- `COMMIT.txt`'s body: the import refused an own-only setup because it required an installed pack; `configure.py`
  required a dummy `--msvc`, and `compile.py` refused a compiler with no SDK headers. Mention the README line.
- `PR.md`: what a user with only an own copy sees change; list the four changes and files; name each test and say
  which fail before the change; "Not in this PR" says wibo gating is brief 78 and the real-compiler end-to-end test
  is brief 74.
- No `Co-authored-by:` line.
