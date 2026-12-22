# Fix 98: GameCube and Wii games can't be started from the Mac's default folder, nor PS2 games with two compilers

Severity: high (on a Mac with the default folder, no GameCube or Wii game can be started). Read 00-README.md first for setup,
tests and the deliverables. Line numbers here are at `33510fe` (upstream/main on 2026-12-22). Found on an Apple silicon
Mac while testing brief 92, which doesn't cause it. Branch: `fix/toolchain-path-with-a-space`.

## The problem

On macOS the toolchains are in `~/Library/Application Support/decompnet/toolchains` (`toolchains.py:215`). Two things break on
the space in that path.

**1. GameCube and Wii.** The first build of a new project fails, so the project isn't made:

    [1/2] SPLIT config/<id>/config.yml
    /Users/<user>/Library/Application Support/decompnet/toolchains/dtk/dtk dol split ...
    /bin/sh: /Users/<user>/Library/Application: No such file or directory

`tool_args` (`consoles/gc_wii/scratch.py:287`) gives the tools' paths to dtk-template's `configure.py`. Its
`tools/project.py` puts them in ninja's commands without quotes (`{dtk} dol split $in $out_dir`, and the same for the
assembler, the compiler, the linker and wibo). dtk-template isn't ours: the app downloads it, pinned.

**2. PS2, `ee-gcc-2.95.2` and `ee-gcc-2.95.3`.** They're Windows programs run through wibo. `ee-gcc.exe` starts `cpp.exe` by its
full path, which is cut at the space, so `cpp.exe` prints its usage text and nothing compiles.

Reproduce both on main, with the toolchains in the default folder:

    uv run python projects/demo-gc/build.py
    uv run pytest -q tests/test_gc.py
    uv run python projects/demo-ps2/build.py ee-gcc-2.95.3
    uv run pytest -q tests/test_ps2.py -k "2.95 or suggest_a_compiler or proven_compiler or never_breaks"

GameCube: 5 errors. PS2: 7 failures. CI doesn't see it: it installs neither CodeWarrior nor, probably, these on its Macs (check).

## What was tried

| Toolchains folder | GameCube | PS2's two |
|---|---|---|
| the default, with a space | fails | fails |
| a symlink without a space to the default one | works | fails |
| a real copy, with no space in its path | not tried | works |

DS, PC, Xbox, PS1, PS3, Game Boy Advance and N64 pass their tests from the default folder. So do CodeWarrior and SN's compiler
for the PSP, tried by hand (brief 99).

Issue #320 was about the same space: the app read a DS project's `build.ninja` wrongly (#321). DS's own `configure.py`
quotes its tools' paths.

## What the PR does

Find out first whether GameCube ever worked from this folder, and since when it doesn't. Then choose. Leads, none tried but the
symlink:

- **GameCube and Wii:** give `configure.py` paths a shell takes as they are. Either quoted ones (`project.py` treats some as
  `Path`s and joins to them, so quoting in `tool_args` alone may not do), or a link without a space that the app keeps,
  for example in the project's own folder. Existing projects must be configured again.
- **PS2:** the fix has to be in what `ee-gcc.exe` sees. A symlink isn't enough: wibo seems to give the program the real path.
  Try a relative path with the toolchain as the work folder, or a short 8.3 name if wibo has them. If only wibo can fix
  it, say so, and it becomes a brief for wibo.
- **Moving the whole toolchains folder** fixes both, but every Mac user's installed toolchains would have to move, and a
  user's home folder can have a space too. Don't do it without asking.

If the two need different fixes, make two PRs. GameCube's comes first.

## Tests

- One that needs no compiler, for each fix: a toolchains folder with a space in its path, and the command that would be
  run (or the `build.ninja` written) names each tool as one word. It must fail without the fix.
- The four commands above pass from the default folder. All the toolchains they need are installed on the user's Mac.
- On Windows and Linux nothing changes. A home folder with a space is common on Windows: check that GameCube works there,
  or say it wasn't checked.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
