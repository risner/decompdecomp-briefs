# Fix 89: GameCube, Wii, DS and PS4 games started from scratch write their tries in A

Severity: high (part of the user's priority). Read 00-README.md, then brief 87, whose design this extends. Line numbers:
find by name. `PR.md` says "Part of #440".

**Depends on brief 87's PR, #437, merged on 2026-12-26.** #431 doesn't cover these: it's for ROM mode (N64, GBA, PS1, PS2, PS3, PSP).

**A** is the project's folder, on the disk. **B** is the temp folder, a RAM disk later.

## Why

Brief 87 builds PC and Xbox games in a working copy in B, and writes A only with what's kept. These four consoles still
build in A: each try writes the source file, the object and ninja's log there. Only their compilers' temporary files go in
B. DS and PS4 also make `build.ninja` depend on every source file, so each try runs configure again, which writes
`build.ninja` and `objdiff.json` in A (read from their `tools/configure.py`, not measured).

## What the PR does

For each console, `Console.builds_in_temp = True`, once its build works in a copy. `ForkProject.working_copy`
(`src/decompnet/forks/project.py`) copies `COPIED` and `COPIED_FILES`, links `orig/` and `build/<version>/target`, and
copies the rest of `build/<version>`. Check for each console what else its build reads, and what's too big to copy:
- **PS4** (`consoles/ps4/project_template`): the same folders as PC. Start here: CI's Linux job builds its demo, and
  so does this Mac in a Linux container (`docker run --platform linux/amd64 python:3.12` in a Colima VM of its own, with
  `clang-5.0.2` and `objdiff-cli` installed): its tests take a minute.
- **DS** (`consoles/nds/project_template`): also `extract/`, and dsd's delinked objects, whose place in `build/` to check.
- **GameCube and Wii** (dtk-template, not ours): `configure.py` is in the root, and `build/` has the tools, the compilers and
  the split game. Link those. `ninja` there also checks the whole game (`build/<id>/ok`), and linking files into the game
  changes `configure.py`: `link` works in A, so look at what a linked file's try does.

## Tests

`tests/test_tries_in_temp.py` for each console's demo: nothing in A changes for a try, an edit or a compiler that isn't
kept, and what's kept changes only its own file. They need each console's compilers, which the user's Mac may not have:
say which ran and where.

## Not in this brief

Forks of community decomps, and the database (brief 88).
