# Fix 25: the tray test fails, not skips, where the system's PyGObject is built for another Python

Severity: low (tests only). Read 00-README.md first for setup, tests and the deliverable. Line numbers are at
`906cf90` (main on 2026-12-04). Found while running the full suite for brief 11 on Ubuntu 22.04.

## The problem

- `tests/test_window.py`, `test_the_tray_borrows_the_systems_gtk_without_its_other_packages` (:186): it skips only
  when `/usr/lib/python3/dist-packages/gi` doesn't exist (:194-196), then asserts `tray._gi() is not None` (:200).
- `src/decompnet/app/tray.py`, `_gi` (:104): when decompdecomp's own Python has no `gi`, it puts the system's
  dist-packages on the path for that one import (:109-121), and returns None when the import fails.
- That import only works when the system's PyGObject was built for the same Python version as decompdecomp's
  (3.12). Its C extension is named for its Python: `gi/_gi.cpython-310-<arch>-linux-gnu.so` on Ubuntu 22.04
  (system Python 3.10), `cpython-311` on Debian 12. With 3.12, `import gi` raises ImportError, `_gi()` correctly
  returns None, and the test fails instead of skipping:
  ```
  E       AssertionError: assert (None is not None)
  tests/test_window.py:200: AssertionError
  ```
- CI doesn't see it: ubuntu-24.04's system Python is 3.12, the same as uv's. Any desktop Linux whose system Python
  isn't 3.12 and has python3-gi installed (Ubuntu 22.04, Debian 12) fails it, on x86-64 as well as ARM.
- Not a product bug: there, `tray.start` (:127) returns False at `_gi() is None` (:135-137) and the app runs without
  a tray icon, as it does on any Linux without PyGObject.

## What the fix should do

- Skip, with a reason that says why, when the system's PyGObject has no C extension for this Python: no
  `gi/_gi.*` file naming this version (`cpython-312`) or the stable ABI (`.abi3.`).
- Keep the test running everywhere it runs today (ubuntu-24.04 CI included).

## The fix

Tried on Ubuntu 22.04 (aarch64, system Python 3.10, PyGObject 3.42.1): the test skips with
"the system's PyGObject isn't built for this Python (cpython-312)".

```diff
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -194,6 +194,9 @@ def test_the_tray_borrows_the_systems_gtk_without_its_other_packages(monkeypatch
     system = "/usr/lib/python3/dist-packages"
     if not os.path.isdir(os.path.join(system, "gi")):
         pytest.skip("needs the system's PyGObject")
+    tag = f"cpython-{sys.version_info.major}{sys.version_info.minor}"
+    if not any(n.startswith("_gi.") and (tag in n or ".abi3." in n) for n in os.listdir(os.path.join(system, "gi"))):
+        pytest.skip(f"the system's PyGObject isn't built for this Python ({tag})")
     monkeypatch.setattr(sys, "path", [p for p in sys.path if p != system])
     for name in [m for m in sys.modules if m == "gi" or m.startswith("gi.")]:
         monkeypatch.delitem(sys.modules, name)
```

Branch: `test/tray-test-skips-other-python-gi`, its own PR from main.

## Tests

- `uv run pytest -q -rs tests/test_window.py`: on ubuntu-24.04 (or any Linux whose system Python is 3.12 with
  python3-gi) the tray test still runs and passes; on Ubuntu 22.04 or Debian 12 with python3-gi it is skipped with
  the reason above; on macOS and Windows it is skipped as before.
