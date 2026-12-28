# Fix 12: in a GameCube or Wii program with two code sections, no function of the renamed one can be matched

Severity: high for such a game (nothing in that section gets a score, whatever an agent writes). Read 00-README.md first for
setup, tests and the deliverables. Line numbers here are at `33510fe`. For issue #377, the user's. Branch:
`fix/gamecube-second-text-section`. Not blocked: brief 91 (PR #446) merged on 2026-12-24 as `7656464`, so start from `main`. The only
game known to need this can't be imported without 91. 91 is in 1.0.12-alpha.1 (2026-12-26), which #316's reporter will try, so this one is what they meet next.

**Done: PR #481, merged on 2026-12-28** (not in a release yet). Issue #377 is closed.

**Changed since:** PR #449 (merged 2026-12-27) builds GameCube and Wii tries in a copy of the project in the temp folder, so measure again before relying on the
table below. PR #467 [n-delic], open, changes when a file is linked (`ForkEngine.link`), which is problem 2's code.

## What happens

dtk names a program's sections, and two can both be `.text`. The import renames the first (`_unique_in`, `scratch.py:595`), so
its functions are in `.text3`, for example, in `splits.txt`, `symbols.txt` and the game's objects. `_create_code_sources` (:878)
gives that code `.c` files. CodeWarrior puts their functions in `.text`. Then:

1. **Nothing scores.** objdiff doesn't pair a function in `.text` with one in `.text3`: no percentage at all, not a low one.
2. **A linked file goes to the wrong place** (what #377 asked): its function lands in the other section.

In the game that needs this, that's nearly all the code dtk found. A REL module with two code
sections (`.text1`) should have the same problem; not tried.

## Checked on 2026-12-23

With brief 91's synthetic program: `repro/text3.py` in its work folder (`~/tmp/pr446`) imports it and measures.

| The same C, equal to the game's code | Score |
|---|---|
| as the app builds it now | none |
| the file's own flag `-pragma "section code_type \".text3\""` | 100% |
| `#pragma section code_type ".text3"` as the file's first line | 100% |

- The pragma works with GC 1.0, 1.2.5n, 1.3.2, 2.0, 2.6, 3.0a5 and Wii 1.3; the flag was tried with 1.3.2 only.
- **A prototype before the pragma wins:** `int f(int);`, then the pragma, then `f`, puts `f` in `.text`. So a pragma in the file has to be
  above `#include "common.h"`. The flag comes before everything, and worked with the prototype.
- C++ members go to the section too (the pragma, 1.3.2).
- With the flag, the linker puts the function in `.text3`.

## The fix

**Give the file the flag in configure.py**, as `extra_cflags` on its `Object(...)`. It's better than a line in the source: agents edit
sources, and a prototype can come first. The section is the one its `splits.txt` entry has, when that isn't `.text`.

Every way a file gets its `Object(...)` has to do it. Find them all; these are the ones seen:

- the import: `_libs_block`, through `_write_configure` (:349) and `_create_code_sources`;
- `split_file` (`app/forkengine.py:1798`), and the sources made for code without a file (around :1700): `dtksplits.add_objects`. It copies a
  neighbour's settings, so also check that a `.text` file next to a `.text3` one does **not** get the flag;
- `set_file_compiler` and `_with_compiler` have to keep it;
- what reads a file's flags for something else than ninja: the permuter, m2c, flag search. Do they take a quoted `-pragma`?

**Projects that exist already:** a REL module's `.text1` files may be in some. Look at how other fixes reach old projects
(`compiler_config`, the tools' version) and say what this one does.

**Windows:** ninja runs commands without a shell there, and the flag has quotes inside quotes. It was only run on macOS. If the quoting
can't be made right for every platform, use the file's first line instead, and protect that line.

## Tests

- Files only (CI has no CodeWarrior): `configure.py` after an import with `.text` and `.text3` files, after `split_file` in each, and after a
  compiler change: the flag is on the `.text3` files and on no others.
- With CodeWarrior, skipped without it: the synthetic program, one function of each section matched, a file linked, and the function's
  address in the right section.
- A game with one code section has the same `configure.py` as before, byte for byte.

## Not in this PR

- The cyclic link order (91) and the toolchains folder's space (98): both merged.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong. Don't name the
game in code, tests, commits or the PR.
