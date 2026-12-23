# Study 45: Visual C++ 2017 on a Windows computer, and /Zi under wine

Severity: feature study (two checks, each may become a small PR or nothing). Read 00-README.md first for setup and the
deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per
PR-sized step (00-README.md, "Deliverables").

## Where things stand

ROADMAP.md, "Visual C++ 2017 on Windows, and /Zi under wine" (:803-804):

1. **On a Windows computer the 2017 pack is untested.** `msvc2015` (`toolchains.toml:1147-...`, ojdkbuild's Build
   Tools 14.16 with the Windows 10 SDK 10.0.17763) is marked `wine = true`: off Windows it runs through wine
   (`project_template/tools/compile.py`, `wine_setup` :43-56); on Windows it runs as it is. CI's Windows job
   (`.github/workflows/check.yml:21`) has no compiler packs, so nothing runs it there. Find out on the user's Windows
   machine: does Setup install the pack, does each of its two compilers (32- and 64-bit) compile the PC demo and
   match, does the LTCG harness link (`tools/ltcg.py:185`, :204 run the linker directly on Windows), and does the
   user's own 2017 copy (the `visualcpp` kit) behave the same. Its runtime DLLs shouldn't be what stops it: both
   `Bin` folders hold the `vcruntime140.dll` and `msvcp140.dll` their `cl.exe` and `link.exe` import (read from the
   pinned archive at `33510fe`, not run). The 2005-2010 pack lacks its own: brief 44.
2. **/Zi with /FS fails under wine** (C1902: no mspdbsrv). No project's build uses /Zi today (`compile.py:59`'s
   `_MSPDB` lists the DLLs cl loads; mspdbsrv.exe is the server it starts). Find out: does any game need /Zi to match
   (a game whose code differs with /Zi, as some do with /Z7 vs none), and does wine run mspdbsrv.exe at all? If
   nothing needs it, the ROADMAP line can say so and close.

## What to find out

For each: the result, and whether it's a PR, a ROADMAP edit, or nothing.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
