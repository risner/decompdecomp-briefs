# Fix 36: migrate some tests out of PC that belong elsewhere.

Severity: low (tests only). Read 00-README.md first for setup, tests and the deliverable. Line numbers are at
`e37ddd2` (main on 2026-12-04). Found while auditing `tests/test_pc.py` for tests that exercise non-PC console
targets (Xbox, NDS) or Wine system behavior with no PC project target.

## The problem

`tests/test_pc.py` holds tests whose subject is not a Windows PC project target:

- `tests/test_pc.py`, `test_a_windows_path_is_what_wine_reads` (:362): a pure unit test of the PC project
  template's `compile.py` `windows_path()` string conversion (`/home/...` → `Z:\home\...`). It builds nothing and
  targets nothing. `tests/test_hostenv.py:14` tests `hostenv.windows_path` the same way.
- `tests/test_pc.py`, `test_wine_is_never_run_without_the_apps_prefix` (:368): runs the template `compile.py
  --wine` and asserts refusal when no Wine prefix is named and when no Wine exists. Wine system behavior, no PC
  project target.
- `tests/test_pc.py`, `test_a_32_bit_games_project_is_offered_32_bit_compilers_only` (:184), line :202: asserts
  `consoles.get("nds").project_compilers(fp)` returns every NDS compiler (NDS does not filter by target). That
  line tests the NDS console, not a PC project target.
- `tests/test_pc.py`, `test_a_projects_first_build_has_its_consoles_build_environment` (:2155), lines :2184–:2186:
  calls `scratch_pe._run` and `scratch_pe._header_compiles` with `platform="xbox"` and asserts
  `asked[2:] == ["xbox", "xbox"]` — directly exercising the Xbox target inside a PC test.

Every other mention of Xbox/NDS/GameCube/Wii in `tests/test_pc.py` is comment-only flavor text inside PC tests
(lines :640–:641, :1028–:1033, :1374, :1398, :4019, :4034, :4970, :4981) and needs no change.

`test_decorated_names()` (:42) is a pure unit test of x86 name decoration with no project/target involved. It's
borderline; leave it unless a scratch/unit test file is created for it.

## What the fix should do

- Move the two Wine unit tests (`test_a_windows_path_is_what_wine_reads`, `test_wine_is_never_run_without_the_apps_prefix`)
  out of `tests/test_pc.py` into `tests/test_wine.py`. They need `from decompnet.consoles.pc import scratch as scratch_pe`
  added to `tests/test_wine.py`, and `test_a_windows_path_is_what_wine_reads` needs its `_template_tool("compile")`
  replaced with an inline importlib load of `compile.py` from `scratch_pe.__file__` (the `_template_tool` helper lives
  in `tests/test_pc.py`).
- Remove the NDS contrast line (:202) from the PC test: NDS compiler offering is NDS's concern. Keep the PC
  target-filtering assertions (:199–:201, :203–:205).
- Make the Xbox block PC-only: the platform-pass-through check at :2184–:2186 should assert `platform="pc"` (already
  covered at :2173 and :2178–:2180), or move the cross-console `platform` pass-through to `tests/test_consoles.py`.
  The AST inspection at :2187–:2193 (that `create` always passes `platform`) is about PC's `create` and stays in
  `tests/test_pc.py`.
- Every test that actually builds or imports a PC project (MSVC 6.0/7.x/14.16/2017, Wine and wibo builds, x86/x64
  targets, pdata, base relocations, RTTI, rich headers, DLLs, the demo-pc import) stays in `tests/test_pc.py`.

## The fix

```diff
--- a/tests/test_pc.py
+++ b/tests/test_pc.py
@@ -359,25 +359,4 @@ def test_a_headers_folder_that_isnt_there_is_named_at_configure(tmp_path):
     assert done.returncode and "Visual C++ 14.16's headers aren't where" in done.stderr, done.stderr
 
 
-def test_a_windows_path_is_what_wine_reads():
-    compile_py = _template_tool("compile")
-    assert compile_py.windows_path("/home/me/Visual C++/Include") == "Z:\\home\\me\\Visual C++\\Include"
-    assert compile_py.windows_path("build/x/y.obj") == "build\\x\\y.obj"
-
-
-def test_wine_is_never_run_without_the_apps_prefix(tmp_path):
-    """compile.py told to run a file through wine with no prefix named would run it in the user's own ~/.wine: it
-    refuses, and says what's missing (wine itself, or the prefix)."""
-    compile_py = Path(scratch_pe.__file__).with_name("project_template") / "tools" / "compile.py"
-    common = ["--config", "c.json", "--compiler", "cl.exe", "--include", "inc", "--output", "x.obj", "--source",
-              "x.cpp", "--wine"]
-    env = {k: v for k, v in os.environ.items() if k not in ("DECOMPNET_WINE", "DECOMPNET_WINE_PREFIX")}
-    done = subprocess.run([sys.executable, str(compile_py), *common], cwd=tmp_path, capture_output=True, text=True,
-                          timeout=30, env={**env, "DECOMPNET_WINE": "/opt/wine/bin/wine"})
-    assert done.returncode == 1 and "DECOMPNET_WINE_PREFIX names no wine prefix" in done.stderr, done.stderr
-    done = subprocess.run([sys.executable, str(compile_py), *common], cwd=tmp_path, capture_output=True, text=True,
-                          timeout=30, env={**env, "PATH": str(tmp_path), "DECOMPNET_WINE_PREFIX": str(tmp_path)})
-    assert done.returncode == 1 and "this computer has no wine" in done.stderr, done.stderr
-
-
 def test_a_pc_build_configures_again_only_when_its_files_change(tmp_path, monkeypatch):
     """Editing a source compiles it without writing build.ninja again (3 s of every compile on a game of 1,400
     units, the permuter's variants too); adding one runs configure, and the new file is built, even when nothing
```

Small edits in `tests/test_pc.py` (line numbers shift after the removal above, so re-check against the file):

- `:202` — delete `assert [c.id for c in consoles.get("nds").project_compilers(fp)] == [c.id for c in consoles.get("nds").compilers]`
- `:2181–:2186` — delete the Xbox comment block and the two `platform="xbox"` calls plus `assert asked[2:] == ["xbox", "xbox"]`

```diff
--- a/tests/test_wine.py
+++ b/tests/test_wine.py
@@ -11,6 +11,7 @@
 import pytest
 
 from decompnet import toolchains, wine
+from decompnet.consoles.pc import scratch as scratch_pe
```

Append the two moved Wine tests to the end of `tests/test_wine.py`, replacing `_template_tool("compile")` with an inline
importlib load of `compile.py` from `scratch_pe.__file__.with_name("project_template") / "tools" / "compile.py"`.

Branch: `test/cleanup-pc-tests`, its own PR from main.

## Tests

- `uv run pytest -q -rs tests/test_pc.py tests/test_wine.py`: the moved Wine tests run and pass in `tests/test_wine.py`;
  `tests/test_pc.py` no longer exercises NDS or Xbox.
- `uv run pytest -q tests/test_consoles.py`: NDS/Xbox console behavior unchanged, still passes.
- No test that builds or imports a PC project is removed: `uv run pytest -q tests/test_pc.py` passes (modulo the
  `needs_tools` skips) with the same PC coverage.
