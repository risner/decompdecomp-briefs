# Study 43: 64-bit PC games, what's left (ROADMAP item F)

Severity: feature study (four separate gaps, each its own PR). Read 00-README.md first for setup and the
deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per
PR-sized step (00-README.md, "Deliverables").

## Where things stand

64-bit games start (ROADMAP.md "Recently done"); item F (ROADMAP.md:805-815) lists what's left. Each part below touches
different code, so each is its own PR:

1. **`__CxxFrameHandler4`'s exception data (Visual C++ 2019 and newer's default).** `funclets_x64`
   (`consoles/pc/scratch.py:1122-1138`) reads `__CxxFrameHandler3`'s FuncInfo (`_cxx_funclets`, :1141-1163) and
   `__C_specific_handler`'s scope tables, not FH4's compressed form. Such a game's funclets stay functions of their
   own, which no C makes. Needs: FH4's format (Microsoft hasn't documented it; LLVM and Wine read it), a reader
   beside `_cxx_funclets`, and a 2019+ 64-bit program to test on (no pack builds one: brief 41, or the user's own copy).
2. **Exact drafts for 64-bit code.** `drafts.exact` (`consoles/pc/drafts.py:334`) reads 32-bit shapes only;
   `WindowsPC.exact_drafts` (`consoles/pc/__init__.py:474-483`) returns none for a 64-bit target (:479). A 64-bit game
   gets Ghidra's drafts only. Needs: which tiny x64 shapes Visual C++ makes most (getters, thunks, `ret` stubs), in
   the same way the 32-bit ones were counted (drafts.py's docstring, :1-15).
3. **PDBs and maps of real 64-bit games.** `consoles/pc/debuginfo.py` and `pdb.py` read them as 32-bit ones; tested
   only on the demo (brief 18, PR #351, fixed where the CodeView record is read). Needs: a real 64-bit game with its
   .pdb (the user's own, read only), and what goes wrong.
4. **Cold parts of whole-program optimised functions.** `pdata_extents` (:1095-1119) joins a function's chained
   `.pdata` parts only where they follow it; a part moved elsewhere (a /GL game's cold code) stays a function of its
   own. Needs: how often it happens, and whether such a part can be made part of its function (one source, two
   ranges: as brief 05, PR #363, does for debug-info files) or set aside. Related to brief 42 (/GL games).

## What to find out

For each part: how many functions of a real 64-bit game it affects (the user's own games, read only), what the fix
would be, and its tests. Then order them: the one that frees the most functions first.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
