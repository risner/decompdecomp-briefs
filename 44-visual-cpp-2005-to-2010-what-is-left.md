# Study 44: Visual C++ 2005-2010 games, what's left (exception stubs, the linker, Windows; RTM or SP1 is brief 47)

Severity: feature study (three small gaps, likely more than one PR; the fourth is brief 47). Read 00-README.md first
for setup and the deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and
one brief per PR-sized step (00-README.md, "Deliverables").

## Where things stand

ROADMAP.md, "What 2005-2010 still lacks" (:782-787), lists four things. One is out of date:

1. **"2005's RTM isn't in the pack": it is now.** `msvc2005` (`toolchains.toml:1064-...`) has decomp.me's 2005 RTM
   (`MSVC/8.0`) and SP1 (`MSVC/8.0SP1`). What's left, that the import can't tell an RTM game from an SP1 one (both
   are Rich header build 50727), is its own study: brief 47. Fix the ROADMAP line there.
2. **The `__CxxFrameHandler3` stub rules need testing again** on games with C++ exceptions (a game rebuilt with 2010
   tools: 6,583 stubs found; a 2005 game without exceptions: none). Find out on a real 2005-2010 game with
   exceptions (the user's own, read only): are all its EH stubs and funclets set aside, and does the rebuild stay
   identical?
3. **wibo 1.2.0 doesn't run these compilers' linkers** (`lstrcmpiW`; the pinned wibo is `toolchains.toml:787`,
   decompals/wibo 1.2.0). Only the demo's build needs the linker today, but brief 42 (/GL games, the harness links
   with Visual C++'s own linker) would. Find out: does a newer wibo release have `lstrcmpiW`, and does it run 2005,
   2008 and 2010's link.exe? If so, the pin's update is one PR.
4. **On a Windows computer the pack is untested**: the compilers need their C runtime (msvcr80, msvcr90 through
   side-by-side manifests, msvcr100), which wibo has built in. Find out on the user's Windows machine: does each
   2005-2010 cl.exe start, compile the demo, and match?

## What to find out

For each of items 2-4: what's true today, what the fix is, and whether it's a PR, a ROADMAP edit, or nothing. Then
order them.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
