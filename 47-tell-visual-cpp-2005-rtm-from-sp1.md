# Study 47: telling a Visual C++ 2005 RTM game from an SP1 one at import

Severity: feature study (the answer decides whether there's a PR). Read 00-README.md first for setup and the
deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and, if a way is found,
one brief for the PR (00-README.md, "Deliverables"). Split out of brief 44, item 1.

## The problem

- The `msvc2005` pack has both 2005 compilers: RTM (decomp.me's widberg/msvc8.0, 14.00.50727.42, `MSVC/8.0`) and SP1
  (14.00.50727.762, `MSVC/8.0SP1`) (`src/decompnet/toolchains.toml:1064-...`, `consoles/pc/__init__.py:52-54`).
- The import picks a game's compiler from its Rich header's version and build (`RICH_BUILDS`,
  `consoles/pc/scratch.py:102-104`). Both are build 50727 there, and the Rich header keeps no more of the version, so
  the import always takes SP1; RTM is chosen per file, by hand, with `try_compiler` (the comment at :99-101).
- A game built with RTM (2005-2006) starts on SP1. Where they make different code, its functions don't match until an
  agent tries RTM. ROADMAP.md:785 still says RTM isn't in the pack; that's out of date (fix it in the PR).

## Ways to try, cheapest first

1. **The manifest.** A program that links the C runtime as a DLL (/MD) carries a manifest (RT_MANIFEST resource)
   naming Microsoft.VC80.CRT and its version. Check which version RTM's and SP1's linkers write (RTM's is believed to
   be 8.0.50608.0, SP1's 8.0.50727.762: verify both with the pack's compilers on the demo). Doesn't help a /MT game.
2. **The static C runtime's code.** A /MT game links the C runtime's library code into itself. RTM's and SP1's
   libraries differ (SP1 fixed some functions). Hash a handful of functions that differ between them and look for
   either in the game. Needs both libraries: the pack keeps `bin` and `include` only (`keep` at toolchains.toml:1072
   and :1078), so the .lib files come from the same archives. Brief 39 (Function ID) may give this for free.
3. **Trial compiles.** At import, compile a sample of the game's small functions (exact drafts, `drafts.exact`) with
   both and take the compiler that matches more, as `search_flags` tries flags. Costs compiles at import; works
   without a manifest or a static runtime. Only meaningful if RTM and SP1 make different code for common functions:
   find out how often they do.
4. **Anything else in the program** that says RTM or SP1: the linker's minor version in the optional header, the
   Rich header's other entries (the linker's, cvtres', the runtime objects' builds).

## What to find out

Which of these tells them apart, on how many games (the user's own 2005-era games, read only, and the demo built with
each), and what's left unknown. Then one brief for the import change: the signal, where it's read
(`Build`, `scratch.py:443-...`), and what the import says when it can't tell.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
