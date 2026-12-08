# Fix 26: two tests fail, not skip, on ARM Linux

Severity: low (tests only, on a computer decompdecomp doesn't support). Read 00-README.md first for setup, tests
and the deliverable. Line numbers are at `906cf90` (main on 2026-12-04). Found with brief 25, running the full suite
on Ubuntu 22.04 on an ARM (aarch64) computer.

## The problem

decompdecomp refuses ARM Linux itself (`toolchains.unsupported_cpu`, `src/decompnet/toolchains.py:128`: "needs a
64-bit Intel or AMD PC for now"), and CI never runs there. But on such a computer two tests fail or error instead of
skipping:

- `tests/test_network.py`: `HOST_GCC` (:15) is true on any Linux with gcc, and the `net` fixture (:20) and every
  `@needs_host_gcc` test import `projects/demo` with it. The demo is "a toy x86-64 game" (`projects/demo/project.toml`):
  its target and agents' attempts are both built with the computer's own `gcc`. On ARM that makes ARM64 objects,
  which `elfobj._arch_of` (`src/decompnet/elfobj.py:84`) refuses (`MACHINES`, :23, has no AArch64):
  ```
  E           ValueError: unsupported ELF machine EM_AARCH64
  ```
  10 errors (tests using `net`) and 1 failure (`test_expired_claims_are_reclaimable`, :101). `tests/test_unit_headers.py`
  imports `HOST_GCC` and `needs_host_gcc` too (:9, :16), so it's covered by the same fix.
- `tests/test_macos.py`, `test_demo_prerequisites_distinguish_path_tools_from_unavailable_compilers` (:241): it fakes
  which compilers are installed, but `test_consoles._missing` (`tests/test_consoles.py:158`) also asks whether the
  compiler can be installed on this computer at all (`tc.supported`), and gcc-2.7.2-kmc has no ARM Linux build:
  ```
  E       AssertionError: assert ['gcc-2.7.2-kmc'] == []
  tests/test_macos.py:249: AssertionError
  ```

## What the fix should do

- Make the demo's skip say what it needs: Linux gcc that makes x86-64 objects, so an x86-64 PC (`platform.machine()`).
  Not adding AArch64 to decompdecomp, and not cross-compiling: the demo is an x86-64 game, and decompdecomp doesn't
  run on ARM Linux.
- Skip the prerequisites test where decompdecomp says the computer isn't supported (`toolchains.unsupported_cpu()`),
  with its own sentence as the reason.
- Nothing changes on the computers these tests run on today (x86-64 Linux in CI, macOS, Windows).

## The fix

Tried on Ubuntu 22.04 (aarch64): `tests/test_network.py`, `tests/test_unit_headers.py` and `tests/test_macos.py`
give no failures; the demo tests skip with "projects/demo needs a Linux gcc (x86-64 ELF)", the prerequisites test
with "decompdecomp needs a 64-bit Intel or AMD PC for now (... this computer's processor is aarch64)". Ruff is clean.

```diff
diff --git a/tests/test_macos.py b/tests/test_macos.py
index a1179fd..78e9f37 100644
--- a/tests/test_macos.py
+++ b/tests/test_macos.py
@@ -241,6 +241,8 @@ def test_finder_can_find_homebrew_uv_without_a_shell_profile(monkeypatch):
 def test_demo_prerequisites_distinguish_path_tools_from_unavailable_compilers(monkeypatch, tmp_path):
     from . import test_consoles
 
+    if why := toolchains.unsupported_cpu():  # (no compiler can be installed there, so every one is missing)
+        pytest.skip(why)
     monkeypatch.setattr(test_consoles, "ZLIB", tmp_path)
     monkeypatch.setattr(toolchains, "installed", lambda tid: {} if tid == "gcc-2.7.2-kmc" else None)
     monkeypatch.setattr(shutil, "which",
diff --git a/tests/test_network.py b/tests/test_network.py
index b9a2d54..fc8f808 100644
--- a/tests/test_network.py
+++ b/tests/test_network.py
@@ -1,3 +1,4 @@
+import platform
 import shutil
 import sys
 from pathlib import Path
@@ -11,8 +12,10 @@ from .handmade import import_project
 from .solutions import SOLUTIONS, WRONG_CLAMP
 
 DEMO = Path(__file__).resolve().parent.parent / "projects" / "demo"
-# projects/demo is a toy x86-64 game built with the computer's own gcc into ELF objects: Linux only
-HOST_GCC = sys.platform == "linux" and shutil.which("gcc") is not None
+# projects/demo is a toy x86-64 game built with the computer's own gcc into ELF objects: Linux only, on an x86-64
+# PC (an ARM computer's gcc makes ARM64 objects, which decompdecomp doesn't read)
+HOST_GCC = (sys.platform == "linux" and platform.machine().lower() in ("x86_64", "amd64")
+            and shutil.which("gcc") is not None)
 needs_host_gcc = pytest.mark.skipif(not HOST_GCC, reason="projects/demo needs a Linux gcc (x86-64 ELF)")
 
 
```

Branch: `test/skip-tests-on-arm-linux`, its own PR from main. It can go in one PR with brief 25 (both are tests that
fail where they should skip); then name the branch `test/skip-where-tests-cant-run`.

## Tests

- `uv run pytest -q -rs tests/test_network.py tests/test_unit_headers.py tests/test_macos.py`: unchanged on x86-64
  Linux (the demo tests run), macOS and Windows; skipped as above on ARM Linux.
