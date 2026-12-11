# Study 39: library functions named and set aside, starting from Ghidra's Function ID, for every console

Severity: feature study (not a bug). Read 00-README.md first for setup and the deliverable. Line numbers here are at
`5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per PR-sized step (00-README.md, "Deliverables").
The first step (PC and Xbox, below) is likely small and can be the first brief. Brief 30 (CHARM) is the other half:
signatures decompdecomp makes itself, for what no shipped database covers.

## The question

A game links in library code it didn't write: the C runtime, MFC, an SDK's libraries, middleware. Agents spend
compiles on it, and most of it can't match without the library's own build. Which of a game's functions are library
code, by name, for each console decompdecomp has, and what does it take to set them aside as the compiler's own code
already is?

## Where things stand

- **Ghidra runs for three consoles, all in project mode.** PC (`consoles/pc/scratch.py:3157`, `consoles/pc/__init__.py:316`),
  Xbox (through the PC's `create`), PS4 (`consoles/ps4/scratch.py:493`, :499), plus the per-object drafts
  (`app/forkengine.py:2985-2986`). The ROM consoles (N64, PS1, PS2, PSP, GBA, PS3) and GameCube/Wii and DS (project
  mode, dtk and ds-decomp) never run it.
- **Ghidra already names library functions on PC, and decompdecomp drops the names.** Ghidra's Function ID analyzer
  matches functions against `.fidbf` databases. The pinned Ghidra (12.1.4, `toolchains.toml:823-837`) ships them
  for Visual Studio 1998 (6.0), 2003, 2005, 2008, 2010, 2012 and 2015, debug and release
  (`Ghidra/Features/FunctionID/data/building_fid.txt` in Ghidra's source at `Ghidra_12.1.4_build`). The names come
  out of `DecompWtfFunctions.java` (`forks/ghidra_scripts/`, its `"source"` field), but `scratch.py:1292` and :1623
  keep a Ghidra name only when its source is `IMPORTED` or `USER_DEFINED`. A Function ID match is `ANALYSIS`, so
  it becomes `func_<address>`.
- **What PC sets aside today:** import thunks (named, `import_thunk`), exception-handling stubs and funclets the
  compiler makes, and the Xbox's XDK library sections (`consoles/xbox/xdklib.py`, `scratch.set_aside_libraries`).
  Statically linked C runtime, MFC and middleware functions stay open for agents.
- **The plan for the other consoles** is ROADMAP.md:692-696 ("Kernel and SDK library code set aside and named (N64,
  GameCube, Wii, DS)"): known-library signatures or a hash list, `Console.library_candidate`
  (`consoles/__init__.py:397`), `Console.sets_aside` (:105), `kits/` for SDKs.

## What to find out

1. **PC and Xbox, with what Ghidra already ships.**
   - Does `analyzeHeadless` run the Function ID analyzer by default on a PE (`forks/ghidra.py:58-...`, no
     `-noanalysis`)? Which `.fidbf` files are in the release zip, and which libraries' functions do they hold (C
     runtime only, or MFC and ATL too)?
   - On the PC demo and on real games of 6.0, 2005, 2010 and 2017 (games the user owns, read only): how many
     functions get a Function ID name, how many of those are right (check against a game with a .pdb or .map:
     `consoles/pc/debuginfo.py`), and how many are wrong. Small functions are where false matches are; Ghidra's
     `building_fid.txt` explains its auto-fail and force-relation rules.
   - A 2017 game: no database is newer than 2015. What fraction matches anyway?
   - What a match should do: name the function (`functions.json`'s names), set it aside as library code (no agent
     claims it, it doesn't count toward the game's progress), or both. The rebuild check (`check_code`) must stay
     identical: a set-aside function still has to come back byte for byte, as the import thunks and stubs do.
2. **The other consoles.** For each, where signatures could come from, and whether Ghidra is the right engine:
   - Ghidra's Function ID with databases built from the SDK's libraries (`Tools -> Function ID -> Populate FidDb`,
     or its headless scripts), from the user's own SDK (`kits/`), never shipped by decompdecomp.
   - The tools each console already uses: dtk (GameCube/Wii) has its own signature matching for runtime functions;
     splat (N64, PS1, PS2, PSP) works from symbol lists; ds-decomp (DS).
   - Running Ghidra at all on a ROM import: its cost (540 MB, a JVM, minutes per game), and whether it loads each
     console's format (an N64 ROM, a DOL, a PSP PRX) without extensions.
3. **How this meets brief 30 (CHARM) and brief 40 (IDA).** Function ID is one engine and one set of databases; say
   what CHARM still has to make (2017 and newer, middleware, consoles), and what a user's IDA could add.

## Likely steps (to confirm)

1. PC and Xbox: keep Function ID names from Ghidra's own databases, with the checks above, and set the functions
   aside. One PR.
2. PS4: the same, if Ghidra's databases or the SDK give any.
3. One console at a time: a signature source and the set-aside step ROADMAP.md:692 describes.

Say which of these are worth doing, in what order, with the numbers from step 1.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
