# Study 58: a DS game's library functions, named and set aside

Severity: feature study (not a bug). Read 00-README.md first for setup and the deliverable. Line numbers here are at
`19328fd` (1.0.11-alpha.3, main on 2026-12-10). Deliverable: a write-up (`58-ds-library-functions-named-and-set-aside-study.md`)
and, if it finds steps worth doing, one brief per PR-sized step. Comes from study 39 (step 4) and brief 50, which
did this for PC and Xbox.

## The question

A DS game links in Nintendo's SDK (NitroSDK, and NitroSystem in many games), the compiler's runtime (Metrowerks'
MSL for ARM) and calls the BIOS through `svc`. Agents spend compiles on that code, and progress counts it as the
game's. ROADMAP.md:693-697 lists "Kernel and SDK library code set aside and named" for the DS, and says DS's BIOS
calls are set aside as assembly without their names. What would it take to recognise the library code, name it and
set it aside, as brief 50 does for PC with Ghidra's Function ID?

## Where things stand (check each)

- A DS project is made by ds-decomp (`dsd`, `consoles/nds/scratch.py`; its docstring, lines 1-3). Study 39 found no
  signature matching in it. Check the pinned version (`src/decompnet/toolchains.toml`, `[dsd]`).
- Stock Ghidra 12.1.4 has no loader for a DS ROM and no Function ID database for ARM (study 39). It can still load a
  raw ARM9 binary at an address, and Function ID databases can be made from object files.
- The Xbox's XDK matcher (`consoles/xbox/xdklib.py:219`) matches the user's own libraries byte for byte, with the
  bytes relocations fill in as wildcards, and names nothing (it sets aside with `generated`). Its relocation table
  (`RELOC_BYTES`) is i386 only.
- Where a match goes, once found: `set_aside.json` (`app/forkengine.py:335`, `forks/objdiff.py:137`) and real names.
  Check how a DS project keeps names (`consoles/nds/__init__.py`, `rename_symbol` at :156).

## What to find out

1. **Where signatures can come from**, without shipping Nintendo's or Metrowerks' code: the user's own SDK and
   compiler (`kits/`), as the Xbox uses the user's own XDK. Which library files (`.a`) does a DS SDK hold, and in
   what format (ELF objects)?
2. **Which engine**: an `xdklib`-style matcher for ARM and Thumb (which relocation types, and how Thumb's `bl` pairs
   are masked), Ghidra's Function ID with databases built from the user's libraries, or what brief 30 (CHARM)
   decides. Say what each costs (Ghidra is 540 MB and a JVM; DS projects don't run it today).
3. **The BIOS calls**: name the `svc` numbers, as PS2's syscalls are (`consoles/ps2/syscalls.py`).
4. **What a game holds**: on a DS game the user owns (read only; ask the user), how much of its code is library
   code, by library, and how much of that is small Thumb functions where byte matching is weakest.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
