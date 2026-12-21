# Study 41: Phase D, games of Visual C++ 2012, 2013, 2015 and 2019 and newer build with their own compiler

Severity: low (a feature in several steps). Read 00-README.md first for setup and the deliverable. Line numbers here
are at `5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per PR-sized step (00-README.md,
"Deliverables"), as a study: each new compiler is its own PR.

## Where things stand

- ROADMAP.md, "Newer Windows games" (:770-...), item D (:788-794): "The same, per generation: SSE2 float code by
  default from 2012, and one toolset for 2015's updates (Update 3 brought the new SSA optimizer). Until then 2015's
  games build with 2017's 14.16, 2019 and newer's too, 2012-2013's with 2010 SP1."
- The packs (`src/decompnet/toolchains.toml`): `msvc` (6.0-7.1, :1029), `msvc2005` (2005 RTM and SP1, 2008, 2010,
  each with its SP1, :1064), `msvc2015` (2017's 14.16, 32- and 64-bit, :1147; "2015 is to join it").
- How a game's compiler is chosen: `RICH_BUILDS` (`consoles/pc/scratch.py:102-104`) maps the Rich header's version
  and build to a pack's compiler; `RICH_BUILDS_X64` (:107) has only 14.16-x64. A build no pack has builds with the
  nearest (`Build.stand_in`, `Build.cannot_match`, :484, :539-568) and says so, or with the user's own copy (the
  `visualcpp` kit, `kits/visualcpp.py`), matched by build.
- /MD: `DLL_RUNTIME_FROM = (14, 0)` (:137) and `builds_md` (:2690): a game importing its C runtime from DLLs builds
  with /MD from 2015 on. Older games linking `msvcrt.dll` or `msvcr71.dll` etc. don't yet (ROADMAP.md:791-794). /MD
  is the whole project's, so a DLL of the game's built the other way builds as the program does.
- Brief 37 lists setup-msvc's builds (all 2010 and older). Brief 35 is about two own copies sharing one id.

## What to find out, per generation

1. **2015 (14.0, Updates 1-3):** a public archive of each update's compiler, pinned by commit and sha256, as the
   other packs' are (CONTRIBUTING.md:228). Does Update 3 differ enough in code from 14.16 that a 2015 game matches
   with it and not with 14.16? (`RICH_BUILDS`' comment at :99-101 names the update builds.) It joins `msvc2015`.
2. **2012 (11.0) and 2013 (12.0):** archives, the SDK each was used with (`headers`, as `msvc2015`'s
   `winsdk-10.0.17763`), and whether wibo runs them or wine must (`wine = true`). wibo 1.3.0 (2026-12-20) added what
   2012 Update 4's `cl.exe` needs (its PR #164), so try that release.
3. **2019 and newer (14.2x, 14.3x):** which builds games use most, archives, `msvc2019`-style entries.
4. **SSE2 by default from 2012:** what the project's flags must say for 2012+ games (`/arch:` in `CL_FLAGS`,
   `configure.py`).
5. **/MD before 2015:** a game importing `msvcr71.dll`, `msvcr80.dll`... builds with /MD and the right headers.
   Per-program /MD or /MT for a game's DLLs (needs per-file flags a file keeps through `split_file`: brief 17's area).
6. For each: the demo or a real game the user owns, built with it, rebuilt identical, and functions matching.

7. **Other 6.0 builds:** issue #303 asks for all of decomp.me's compilers (https://github.com/decompme/compilers). Its
   reporter got nearly 100 matches in a stalled game from `msvc6.5pp`, which no pack has. Is that 6.0 with the
   Processor Pack, and where does its code differ from the 6.0 the `msvc` pack has? Only builds whose code differs are
   worth adding.

## Order to suggest

2015 Update 3 first (it joins an existing pack, the code path exists), then /MD before 2015, then 2012/2013, then
2019+. Say why if another order is better.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
