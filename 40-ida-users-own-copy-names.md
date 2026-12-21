# Study 40: names (and library functions) from the user's own IDA, read from a file IDA writes

Severity: feature study (not a bug). Read 00-README.md first for setup and the deliverable. Line numbers here are at
`5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per PR-sized step (00-README.md,
"Deliverables").

## The idea

A user with their own IDA (Free, Home or Pro) opens the game by hand. IDA names library functions it recognises
(FLIRT) and the user may name more. IDA writes a file of what it knows, and decompdecomp reads that file at import, as
it reads a game's own .map or .pdb. decompdecomp never runs IDA, never ships it, and never sends anything anywhere: it
reads a file the user gives it. Brief 39 does the same from Ghidra's Function ID; this adds what IDA knows.

Issue #270 asks for something close: feeding a game's existing Ghidra project, or names from other work on it, into a
decompdecomp project. A reader for a names file could serve both, whichever tool wrote the file.

## Where things stand

- **decompdecomp already reads a names file beside the program.** `consoles/pc/debuginfo.py`: `find` (:477-...)
  takes a matching .pdb, else a `.map` beside the game with its name (:501), else COFF symbols. `from_map` (:406-438)
  reads a Microsoft linker map: it needs its "Timestamp is" line to be the program's, and lines of
  `seg:offset name address [f] object`. What it finds becomes functions.json's names and each function's source file.
- **IDA's own map has another shape** (to confirm): segments, then "Publics by Value", with no timestamp, no address
  column and no object files. `from_map` would return None for it.
- **What IDA editions allow** (hex-rays.com/ida-free, 2026-12): IDA Free is non-commercial, x86 and x64 only, has a
  cloud decompiler, and has no IDAPython, SDK, idalib or headless mode. IDA Home has IDAPython and idalib. So with Free,
  only what IDA's menus write can reach decompdecomp.

## What to find out

1. **What each edition can write without scripting**, from File > Produce file: a MAP file, an IDC dump of the
   database, an ASM/LST listing, a C file from the decompiler (Free's cloud decompiler: Hex-Rays says it lacks
   "certain advanced commands"; is Produce C one?). Try each with IDA Free 9.x on a small program (the PC demo).
2. **Which of them says a function is library code.** IDA marks FLIRT matches as library functions (the FUNC_LIB
   flag); a MAP file has names only. Does the IDC dump keep the flag? Does any menu export the list of library
   functions?
3. **Does IDA Free apply FLIRT signatures at all**, and which (the Visual C++ runtimes, MFC)? The free page doesn't
   say. Compare Free and Home on the same program.
4. **How to know the file is this program's.** IDA's map has no timestamp. Check the names against the functions the
   import found (most named addresses must start a function), or record the program's SHA-1 in the file's name, or
   ask the user at import. A file from another build must be refused with a sentence, as `from_map` does today.
5. **Where it fits:** a reader beside `from_map` (an IDA map or IDC dump, found as `<game>.ida.map` or chosen at
   import), its names into functions.json, its library functions set aside as brief 39's are. What wins when the
   game's own .pdb or .map, Ghidra's Function ID (39) and IDA disagree: the game's own first.
6. **Other consoles:** IDA Home and Pro read more than x86. Only if PC works.

## Not in scope

- decompdecomp running IDA (no idalib, no headless): the user runs IDA by hand.
- Sending a game's code anywhere. The user's choice to use IDA's cloud decompiler is theirs, in their IDA;
  decompdecomp reads only the file they give it.
- IDA's signature files themselves: never copied or shipped (brief 30).

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
