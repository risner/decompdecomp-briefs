# 57: a GameCube or Wii game's library functions that dtk's signatures name are set aside

Severity: low-medium. Read 00-README.md first for setup and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10). Comes from study 39 (its "Steps, and which are worth doing", step 4) and
brief 50 (PR #394, merged 2026-12-18 as `43269a2`), which did the same for PC and Xbox with Ghidra's Function ID.
Part of issue #379, which also asks for the SDK's matrix and vector functions (`PSMTX`, `PSVEC`, `C_MTX`, `C_VEC`):
dtk's signatures name none of those, so they're left for brief 30.
Branch: `feat/gamecube-wii-library-functions-set-aside`. It waited for brief 50's PR, which is merged: start from
`upstream/main` (see "Before you start").

## The problem

A GameCube or Wii game links in Nintendo's SDK (Dolphin OS, DVD, EXI, SI, VI and the rest), Metrowerks' runtime
(MSL's `printf`, `memset` and the like, the C++ runtime's init and exception code) and MetroTRK. Agents spend
compiles on that code, and progress counts it as the game's. ROADMAP.md:693-697 ("Kernel and SDK library code set
aside and named") lists it as not done.

Study 39 found that the pinned dtk (v1.8.4, `src/decompnet/toolchains.toml:750`) already recognises part of this code
by signatures of its own (about 140, in dtk's `assets/signatures/*.yml`), and names those functions in `symbols.txt`
while it finds the game's split. decompdecomp keeps the names but sets nothing aside: the functions stay open to
agents and in progress.

## Before you start

1. Check every claim here (00-README.md). In particular:
   - dtk v1.8.4's signature list, what it covers, and how its output tells a function named by a signature from one
     named any other way (a `symbols.txt` attribute, dtk's log, or only by comparing names with the signature
     list). If nothing in the output says so, say what the choices are before building on one.
   - How decompdecomp starts a GameCube or Wii project and keeps dtk's names (`consoles/gc_wii/scratch.py`;
     `consoles/gc_wii/__init__.py:110-116`, which renames in every `symbols.txt`).
2. Brief 50's PR (#394, merged 2026-12-18 as `43269a2`) makes two fixes this brief needs: `set_aside.json` entries
   the user gives back stay given back (`network.reopen`, `forkengine.sync`), and its `"functions"` by address are
   read (`forkengine._set_aside`). Both are on `upstream/main`: work on top of it.
3. A GameCube or Wii project has no `functions.json`, so `set_aside.json`'s `"functions"` by address
   (`forks/objdiff.py:137` `expand_set_aside`) can't reach it. Its symbol form (`{"<symbol>": why}`) can. Check
   that against how `forkengine._set_aside` (`app/forkengine.py:335`) reads it for a dtk project.

## What a fix should do

1. After dtk's analysis, the import writes `config/<version>/set_aside.json` with every function dtk named from its
   signatures, by symbol, with a reason naming the library: `"OSInit": "library code: Dolphin OS's OSInit, as dtk's
   signatures match it"`. A project of the whole program (scope `PROGRAM`) keeps them open, as for PC.
2. A project made before gets them the way GameCube and Wii projects get other new rules. Find out whether that
   console has an upgrade ladder like PC's (`consoles/pc/__init__.py`, `ANALYSIS` and `on_start`). If dtk's
   analysis has to run again, prefer one line in the project's feed saying how to get them, as brief 50 did, over
   running it at the app's start.
3. The rebuild check stays identical: a set-aside function builds as it did.

## Not in this brief

- The rest of the SDK and runtime, which dtk's signatures don't cover. That needs signatures made from the user's
  own SDK libraries (`kits/`), matched as the Xbox's XDK matcher (`consoles/xbox/xdklib.py`) matches x86, but for
  PowerPC relocations. That is brief 30's work (CHARM), or a later brief from it.
- The N64 (splat): no signature matching there either; brief 30.

## Tests

- A dtk project whose `symbols.txt` has functions named by signatures gets a `set_aside.json` listing exactly those,
  with their reasons, and sync sets them aside while the scope is the game's own code.
- A function given back stays open after the next sync.
- Whatever reaches projects made before (the feed line, or the step itself), once.

Commands: as 00-README.md, with `tests/test_gc.py` and `tests/test_scope.py` as the relevant tests.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
