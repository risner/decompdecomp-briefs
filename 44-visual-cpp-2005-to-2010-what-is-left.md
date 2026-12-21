# Study 44: Visual C++ 2005-2010 games, what's left: exception stubs, and the pack on Windows

Severity: feature study (two small checks, each may become a PR or nothing). Read 00-README.md first for setup and the
deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per
PR-sized step (00-README.md, "Deliverables").

ROADMAP.md, "What 2005-2010 still lacks", lists four things. Two have briefs of their own: telling an RTM game from an
SP1 one (brief 47) and the linkers under wibo (brief 85, with wibo 1.3.0). This study is the other two.

## What to find out

1. **The `__CxxFrameHandler3` stub rules on games with C++ exceptions.** They've been tried on a game rebuilt with
   2010's tools (6,583 stubs found) and on a 2005 game without exceptions (none). On a real 2005-2010 game with
   exceptions (the user's own, read only): are all its EH stubs and funclets set aside, and does the rebuild stay
   identical?
2. **The `msvc2005` pack on a Windows computer.** The compilers need their C runtime (msvcr80, msvcr90 through
   side-by-side manifests, msvcr100), which wibo has built in. On the user's Windows machine: does each 2005-2010
   cl.exe start, compile the demo, and match?

For each: what's true today, what the fix is, and whether it's a PR, a ROADMAP edit, or nothing.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
