# Fix 29: a PC program built with Borland C++ or MinGW is said to be Visual C++ 2.0

Severity: medium (the import starts, tells the user to find a Visual C++ 2.0 copy, and nothing can ever match). Read 00-README.md first for setup, tests and the
deliverables. Line numbers here are at `724b4d5` (upstream/main on 2026-12-25). Reported on Discord, no issue yet. Branch: `fix/borland-is-not-visual-cpp-2`.

## The problem

`describe` (`src/decompnet/consoles/pc/scratch.py:638`) reads the compiler from the Rich header. A program without one goes by its linker's version (:666-672), and there
every major version 2 is "2.0". The comment above it says that Visual C++ 2.x's linker is 2.5x. Other tools write a 2 too:

| Linker version | Whose | Seen on 2026-12-25 |
|---|---|---|
| 2.25 | Borland's TLINK32 and ILINK32 | 24 programs, all 32-bit, each with "Borland" in it |
| 2.18, 2.30, 2.50, 2.56 | GNU ld (MinGW), probably | 20, ten of them 64-bit |

None of the 44 has a Rich header, and all were given "built with Visual C++ 2.0 (by its linker's version)", with no word about Borland. `cannot_match` then says to set up a Visual C++ 2.0 copy. They were read
with `describe` only, not imported, and are small launchers and tools, not games.

## What to do

1. **Name it only when it can be true.** A 64-bit program isn't Visual C++ 2.0, and neither is a linker version below 2.50. Those give `version = None`. That leaves GNU ld's 2.50 to
   2.56 on 32 bits: find a second sign (section names such as `.eh_frame` or `.CRT`, "GCC: (" or "Mingw" in the file), and check it on real Visual C++ 2.x programs, if the
   user has any.
2. **Say Borland when it's Borland:** linker 2.25 and the runtime's own text ("Borland C++ - Copyright", check the exact text in several versions). Delphi has the same linker version: tell
   them apart, or say "Borland C++ or Delphi".
3. **Then what?** decompdecomp has no Borland compiler, so its own code can't match. Refuse in `blockers`, or start with a sentence in `cannot_match`? Ask the user. With `version = None`
   and nothing else changed, `pack_version` falls to the default pack, which is as wrong as before, so one of the two is needed.
4. A program can hold both. Visual C++'s linker writes a Rich header and its own version, so a game with a Borland DLL beside it isn't affected: each program is described alone.
   Check that the DLL gets its own answer.

## Tests

In `tests/test_pc.py`, with headers made by hand: 2.25 with Borland's text, 2.25 without it, 2.56 on 64 bits, and a true Visual C++ 2.x (2.5x or 2.60, with nothing else) that still says "2.0".

## Not in this PR

A Borland compiler. Issue #410 asks for own compilers other than Visual C++ on PC (Intel's): that would be a study for both.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong. Don't name the game.
