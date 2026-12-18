# Fix 84: two tests make a file unreadable with chmod, which does nothing for root

Severity: low (tests only). Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at
`645c3da` (upstream/main, 2026-12-18); code moves, so find things by name and give today's numbers in what you deliver.
Branch: `test/unreadable-copies-as-root`.

## The problem

Two tests check that a user's own compiler copy that can't be read (wrong permissions, a dropped mount) is skipped
instead of stopping every build. Both make it unreadable with `chmod(0o000)`. Root reads it anyway, so when the tests
run as root (a Docker container, a CI image, `sudo`):

- `tests/test_pc.py:6014`, `test_build_env_survives_an_unreadable_own_copy`, fails where wine is installed: the copy
  is read, it's one wine runs, and `wine.build_env()` gives wine's environment where the test expects `{}`.
- `tests/test_kits.py:679`, `test_build_env_keeps_wine_for_a_readable_copy_despite_an_unreadable_sibling`, passes
  without testing anything: nothing is unreadable.

The app is right: as root the copy can be read, so it's used. Only the tests are wrong.

## Reproduce

As root on Linux with wine on the PATH:

    uv run pytest -q tests/test_pc.py -k unreadable

As a normal user the same test passes. Without wine it passes as root too, because `build_env` gives `{}` anyway.

## Why not a path that doesn't exist

A missing path and an unreadable one go through different code. `kits.find` (`src/decompnet/kits/__init__.py`) returns
None for a missing folder at its `is_dir()` check; an unreadable one gets past that and raises `PermissionError` when it's
listed, which is what the `except OSError` there and in `kits.compilers` are for. A missing path would leave them untested.

## What the fix should do

- Raise the `PermissionError` from the test instead of relying on the disk: `monkeypatch` `Path.iterdir` so it raises
  for the copy's bin folder and lists every other folder as before. Tried on the first test: it passes as root.
- First assert that `wine.build_env()` isn't `{}` while the copy can be read (with `wine.find` stubbed, as the second
  test does), so the test shows that the unreadable copy is what empties it, with or without wine installed.
- The second test's unreadable thing is a file (`lib/xapilib.lib`), not a folder: find how the kit reads it, and make
  that read raise. This one is untried.
- Look for other tests that use `chmod` to make something unreadable (`git grep chmod -- tests`), and say which are
  fine as they are.
- Nothing under `src/` changes.

## Tests

Both tests as a normal user and as root (a container is enough), with and without wine on the PATH. Then take away each
`except OSError` the tests are for and check that they fail: that shows they test what they say. Then ruff and the full
suite, as 00-README.md says.

## Commit and PR

- Suggested title: `The unreadable-copy tests check what they say when run as root`.
- `PR.md` says that the app doesn't change.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
