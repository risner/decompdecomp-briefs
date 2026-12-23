# 51: a PC game's library functions found exactly, from the libraries of the Visual C++ that built it

Severity: medium. Read 00-README.md first for setup and the deliverables. Line numbers here are at `5182113` (main on
2026-12-09). Comes from study 39 (`39-library-functions-named-by-ghidra-function-id-study.md`). Builds on brief 50,
whose PR #394 merged on 2026-12-18 (`43269a2`): start from `upstream/main`, which has 50's code for `"names"` and
`set_aside.json` (no stacked PR). It still needs brief 53's libraries. Branch:
`feat/library-functions-from-own-visual-cpp`.

## The problem

Ghidra's Function ID (brief 50) knows the libraries of the builds its databases were made from. It doesn't know:

- the service packs and patched builds those databases weren't made from. A game built with 6.0 SP6, or 2008 SP1,
  matches only where its library code didn't change;
- Visual C++ .NET 2002 (7.0), 2013 and 2022: no database at all;
- functions under about 15 instructions: in study 39, only 9-11% of library functions under 32 bytes matched, against
  69-77% of bigger ones. Most of a C runtime's functions are small;
- exact names where several functions have the same code: Function ID gives one of them (a `CStringT<char>` member
  for a `CStringT<wchar_t>` one).

The Xbox already does better for its own libraries. `consoles/xbox/xdklib.py` matches the user's own XDK `.lib`
files against the game byte for byte, with relocated fields as wildcards (`match`, :190). Small functions are
accepted when a library neighbour vouches for them (`match_small`, :158). Only names and reasons are written to the
project, never the library's bytes. PC has the same libraries within reach: the user's own Visual C++ copy (the
`visualcpp` kit, `kits/visualcpp.py`), and the archives the compiler packs come from.

Issue #299 asks for this: its reporter matched 300 library functions from `.lib` files with a script of their own
(https://github.com/monyarm/outmatch). n-delic answered that the Xbox matcher pointed at a Visual C++ copy's `Lib`
folder, or at any folder of `.lib` files, is the part he'd most like to see. Brief 50 (PR #394) covers what Ghidra
recognises.

## Where things are

- `src/decompnet/consoles/xbox/xdklib.py`: `members` (:47), `code_sections` (:71), `_pattern` (:121), `libraries`
  (:146), `match_small` (:158), `match` (:190), `set_aside_xdk_functions` (:219). i386 only: `I386 = 0x14C`, and
  `RELOC_BYTES` lists only i386 relocation types. LTCG members (no machine code) are skipped.
- `src/decompnet/consoles/xbox/scratch.py:351` `set_aside_libraries`: finds the user's XDK copy whose build is the
  game's (`kits.folders(KIT)`) and calls the above. Today its matches stay `func_<address>`: the matched symbol
  (`LibraryFunction.symbol`) is only in the reason.
- `src/decompnet/kits/__init__.py`: `folders` (:141), `compilers` (:156), `OwnCompiler` (:35). `kits/visualcpp.py`:
  the copy's layouts by version (docstring), `BIN` and `X64_BIN`.
- `src/decompnet/consoles/pc/scratch.py`: `Build.own` (:451), the user's own copy that builds the game when the packs
  don't; `create` (:3104).
- `src/decompnet/toolchains.toml`: the packs. `[msvc2005]` (:1064) and `[msvc2015]` (:1147) `keep` only `Bin` and
  `Include`. Their archives also hold `lib/`: `widberg/msvc8.0` has `lib/libcmt.lib`, `lib/libcpmt.lib` and
  `atlmfc/lib/nafxcw.lib`; `archaic-msvc/msvc900` and `msvc1000_sp1` have `VC/lib/…` and `VC/atlmfc/lib/…`;
  `ojdkbuild/tools_toolchain_vs2017bt_1416` has `VC/Tools/MSVC/14.16.27023/lib/x86/{libcmt,libcpmt,libvcruntime}.lib`
  and the x64 ones. The `[msvc]` pack's 6.0, 7.0 and 7.1 archives have no C runtime libraries (7.1 has only
  `MFC/lib`).

## The XDK's libraries: where they come from, and whether the version matters

Read at `33510fe`; no XDK was at hand. Check each point on the user's copies, and answer the questions in `PR.md`.

- **Where they come from:** only the user's own XDK, set up in Setup (`kits/xdk.py`). decompdecomp downloads none of it
  and copies none of it into a project. `libcmt.lib` here is the XDK's; no Visual C++ pack installs one (brief 53).
- **What they're used for:** matching. The matched functions are set aside. The libraries read are the ones the XBE's
  version table names, plus `libcmt`, `libcpmt`, `libc` and `libcp` (`xdklib.py`, `ALWAYS`). Without an XDK the game still
  imports and builds, but that code stays open to agents.
- **The one place they're linked:** a harness file's `// HARNESS-LINK: d3d8ltcg.lib` line
  (`pc/project_template/tools/ltcg.py`). Nothing found gives `link.exe` the XDK's `lib` folder: no `/LIBPATH`, no `LIB`.
  So the bare name should fail unless the user's environment has it. Try it, and write a brief if it does.
- **The compiler is a separate matter.** The version table's XDK build picks it (`xbox/scratch.py`, `game_info`): 5233
  and later is 7.1, 4627 is the pack's 7.0, and earlier ones are 7.0 builds only that XDK has.
- **Which copy is matched:** the one whose build is the game's, else the first copy set up, whatever its build
  (`set_aside_libraries`). The message says "your XDK's libraries" either way, not that the build differs.

Questions to answer:

1. How much does the build matter? Match one game against its own XDK and against another build, and count the functions
   found, and any found wrongly. A match is byte for byte, so another build should find fewer, not wrong ones; the small
   functions (`match_small`) are the likeliest exception.
2. Should the import name the build it matched with when it isn't the game's? If yes, it's a small part of this PR.
3. The version table gives each library its own build. Do games mix builds, so that one copy isn't enough?

## What to do

1. **Make the matcher shared.** Move `members`, `code_sections`, `_pattern`, `libraries`, `match` and `match_small`
   out of `consoles/xbox/xdklib.py` into a module both consoles use (for example `consoles/pc/libmatch.py`), with no
   change in behaviour for the Xbox. `tests/test_xdklib.py` keeps passing unchanged, apart from imports.
2. **Find the game's libraries.** For the Visual C++ the game was built with (the Rich header's build, as `describe`
   reads it: `consoles/pc/scratch.py:625`), look in order:
   - the user's own copy of that build (`kits.folders("visualcpp")`): its `lib` and `atlmfc/lib` (`MFC/lib`, `ATL/lib`
     in 2002 and 2003; `VC/Tools/MSVC/<version>/lib/x86` and `atlmfc/lib/x86` from 2017), and, from 2015, the
     Windows Kits' `ucrt` libraries (`libucrt.lib`) beside it;
   - the pack's, if the pack keeps them (below).
   Decide with the user whether a folder of `.lib` files the user picks (#299: middleware, a game's own libraries) is
   part of this PR or a later one. The list below doesn't apply to such a folder. Match only libraries a game of that
   build can have linked: `libc`, `libcmt`, `libcp`, `libcpmt`, `libvcruntime`, `libucrt`, `nafxcw`/`uafxcw`, `atls`
   and their debug forms. Don't use import libraries (`msvcrt.lib`'s members are mostly import stubs), and never write
   library bytes into the project.
3. **Packs (decide with the user).** Keeping the archives' `lib/` folders makes the matcher work without a copy of
   the user's own. The cost is disk space and a `toolchains.toml` change (`keep` entries for the lib folders, or for
   the few `.lib` files above). Measure the sizes first. If the user prefers, leave the packs as they are and match
   only from the user's own copies.
4. **x64.** Add AMD64 (`0x8664`) to the machines `code_sections` reads, with its relocation types:
   `IMAGE_REL_AMD64_ADDR64` (0x01, 8 bytes), `ADDR32` (0x02, 4), `ADDR32NB` (0x03, 4), and `REL32` to `REL32_5`
   (0x04-0x09, 4). Check these against the PE/COFF specification.
5. **Use the matches.** In `create` (and in Reimport's `reanalyse_program`), before brief 50's Function ID step
   (`name_library_functions` on main): each
   function whose extent is the library function's (as `set_aside_xdk_functions` checks with `exact`) gets the
   library symbol's `plain_name` in `"names"`, and an entry in `set_aside.json`:
   `"library code: CFoo::Get from nafxcw.lib (afxwin1.obj), as your Visual C++ 2008 SP1's libraries match it"`.
   Function ID then only adds what this didn't find. Debug information and exports still come first.
6. **The Xbox's names.** With the matcher shared, give the Xbox's XDK matches their names too: `lf.symbol`'s
   `plain_name` into `"names"`, as in step 5. Their `generated` reason stays as it is.
7. **The rebuild check stays identical**, as in brief 50: set-aside functions build from their objects.

## How to reproduce

Import a game built with a Visual C++ the user has a copy of (for example their 2005 or 2008 copies), with that copy
set up in Setup. Library functions Function ID didn't match, especially small ones such as `_strlen`, `__alloca_probe`
or `_memset`, are `func_<address>` and open.

## Tests

Use `tests/test_xdklib.py`'s way: homemade COFF archives, no Microsoft library involved.

- An i386 archive and a program with one of its functions: the function is named and listed in `set_aside.json`.
- The same for an AMD64 archive, with a `REL32` and an `ADDR64` field wildcarded.
- A small function next to a matched one is accepted, and the same function alone is not (`match_small`).
- Debug information's name wins over the library's.
- No library bytes are written anywhere in the project.
- The Xbox's matches now have names, and its other behaviour is unchanged (`tests/test_xdklib.py`).
- The rebuild check stays identical.

Commands: as 00-README.md, with `tests/test_xdklib.py` and `tests/test_pc.py` as the relevant tests.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
