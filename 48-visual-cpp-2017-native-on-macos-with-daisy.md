# Study 48: Visual C++ 2017's compiler as a native arm64 Mac program (DAISY), plugged into a pack's folder

Severity: feature study (not a bug). Read 00-README.md first for setup. decompdecomp line numbers are at `5182113`
(upstream main on 2026-12-07); DAISY line numbers are at `ad7f83d` (nullmoth/daisy main on 2026-12-09). The research
behind this brief was shallow: expect errors, and correct them.

Deliverable: not a diff. In the work directory:
- `48-visual-cpp-2017-native-on-macos-with-daisy-study.md`: what was run, what came out, and the answer to each
  question below;
- `samples/` (the 10 sources), the comparison script, and the logs (`script`);
- one brief per PR-sized step the results support: the in-between tool, the decompdecomp PR, and a DAISY PR only if
  one turns out to be needed.

## Why

On macOS, decompdecomp runs the 2017 pack's compilers through wine (`toolchains.toml:1137-1166`, `wine = true`), and
on Apple silicon that wine runs on Rosetta 2. Apple has said macOS 27 is the last release with full Rosetta 2
(https://www.macrumors.com/2025/06/10/apple-to-phase-out-rosetta-2/). DAISY (https://github.com/nullmoth/daisy)
rewrites a Windows program ahead of time into a native Mac program. If a DAISY-converted `cl.exe` makes the same
objects as the real one, the 2017 compiler can run on an Apple silicon Mac with no wine and no Rosetta.

## The plan this study tests

The user converts the compiler with DAISY; decompdecomp never runs DAISY. In between, a small tool:

1. takes a pack's version folder (`msvc2015/14.16-x64`) and gets the matching 64-bit-hosted compiler from the same
   pinned download;
2. runs DAISY's converter on it;
3. puts the result into the version folder as `HostMacArm64/`, the program under a fixed name, `cl`;
4. compiles test files with both compilers, compares them, and writes a stamp file (the `c2.dll` hash, DAISY's
   version, the result).

decompdecomp, on an Apple silicon Mac, prefers `<version>/HostMacArm64/cl` when it has a passing stamp, and runs it
without wine. As few changes as possible on both sides: none in DAISY unless the results force one.

The folder name is a choice to confirm: not `HostArm64`, because Visual Studio 2022 ships `bin/Hostarm64` (Windows
on ARM compilers), so a user's own copy could have one holding Windows programs.

## Scope

- **In:** the `msvc2015` pack's 64-bit compiler (`14.16-x64`, cl 19.16.27027.1); converting it on the user's Apple
  silicon Mac; proving the objects are the same; what the tool and decompdecomp's PR must do.
- **Out:** building the tool or the PR (those are the briefs this study writes); other Visual C++ versions; the
  user's own copies (`kits/visualcpp.py`); `link.exe` and link-time code generation; debug information (`/Zi`, `/Z7`:
  decompdecomp's builds use neither, `clflags.py:22-24`); Intel Macs; Linux and FreeBSD. License: the user's call,
  decided (decompdecomp never runs DAISY; the user converts their own copy). Don't reopen it.
- **Out: 32-bit code entirely.** No 32-bit target (the pack's `14.16`), and no DAISY 32-bit route. If this study
  works, the older 32-bit compilers wibo runs (Visual C++ 6.0-2010) are a separate study: wibo against a DAISY
  conversion of them to arm64, for speed and for identical output.

## Game names

00-README.md's rule holds here: no game's name or files in anything delivered. The test project (below) is a real
game's, and its folder name is the game's name. In the write-up, the briefs, the logs, the scripts and the commands,
call it "the test project" and nothing else; don't copy its sources, objects or program into the work directory; and
before handing anything over, search every file in the work directory for the project's folder name and the game's
program name and remove them (a log made by `script` records every path it shows).

## Where things stand (read in the code; not yet run)

### The compiler: `MyCL`

- **The test project.** Ask the user which of their PC projects to use, and confirm it before using it: a 64-bit
  game whose project builds with `MSVC/14.16-x64` (`.decomp.wtf.json`'s `compiler`; `MSVC_VERSION` in its
  `tools/configure.py`, `:29` in a current project), with `config/<version>/file_compilers.json` naming no other
  compiler (else test only the files that use 14.16-x64), and with its objects already built through wine. The one
  read for this brief had thousands of files, all with 14.16-x64, flags `/nologo /c /O2 /W3 /EHsc` (`:30`), headers
  the pack's `14.16-x64/Include` then `winsdk-10.0.17763/Include`, runner `--wine`. Check those against the project
  chosen, and note its own flags (`file_flags.json`).
- The pack's `14.16-x64/Bin` is Visual C++'s `bin/Hostx86/x64` (`toolchains.toml:1166`): a `cl.exe` that itself is a
  32-bit program, making 64-bit code. It stays the reference, run under wine as decompdecomp runs it; it is not
  converted.
- The same download (ojdkbuild `tools_toolchain_vs2017bt_1416` at `d3cdb9a6`, sha256 `f5e906cb...3358ac1`) also has
  `bin/Hostx64/x64`: a 64-bit `cl.exe` of the same build making the same 64-bit code. That is **`MyCL`**, the one
  DAISY converts (its 64-bit route, the one the user has working). Unlike `Hostx86/x64`, it has `mspdb140.dll`,
  `mspdbcore.dll` and `msobj140.dll` beside it. (The user's first try converted `Hostx64/x86`, which makes 32-bit code:
  not used here.)
- Nothing promises that a 64-bit-hosted and a 32-bit-hosted `cl` of one build give the same bytes. So there are two
  questions, kept apart: does `Hostx64/x64` under wine match the pack's `Hostx86/x64` under wine (a Microsoft
  question), and does DAISY's `MyCL` match `Hostx64/x64` under wine (a DAISY question)?

### What DAISY builds in, and the MISSING lines

- DAISY loads no Windows DLL while a program runs. It builds every DLL into the program when it converts: those in
  the converted folder that are linked or named inside another file it builds (`tools/daisy64.py:97-117`). Windows'
  own (`api-ms-*`, `ucrtbase`, kernel32 and the rest) it supplies itself (`:58`, `w64/`). So DLLs copied beside a
  converted program change nothing; the converted folder must hold everything.
- What the compiler needs, from the imports and the DLL names inside `cl.exe`, `c1xx.dll` and `c2.dll`: `cl.exe`,
  `c1xx.dll` (`c1.dll` for C), `c2.dll`, `1033/clui.dll`, `vcruntime140.dll`, `msvcp140.dll`, and probably
  `mspdb140.dll`, `mspdbcore.dll`, `msobj140.dll`. The rest they name is for unused features (`/analyze`, `/clr`,
  PGO). DAISY's walk lists the top folder only (`daisy64.py:109`): check how `1033/clui.dll` was found (it loaded in
  the user's run).
- A function DAISY doesn't have is bound to a stub that logs it once and returns 0 (`w64/loader.c:161-187`). The four
  the user saw (`_itow_s`, `_wdupenv_s`, `_get_wpgmptr`, `_wsplitpath_s`) return 0, "success", without writing their
  result. They are C runtime functions, not missing libraries. The user's run only printed the banner: `c1xx.dll` and
  `c2.dll` load only when cl compiles (deferred, `w64/loader.c:255-279`), so their missing functions are unknown.
  `W64_MISSING=1` lists every unresolved import at start; `W64_STRICT=1` stops at the first one called
  (`w64/loader.c:186`, `:295`).

### How the converted program behaves on a command line

- **Its folder.** Started from inside its `.app`, it sets `W64_ROOT` to the `data` folder beside the app
  (`tests/w64/exe_main.c:30-36`, copied into each build by `daisy64.py:206`) and changes into it
  (`w64/loader.c:422`). With `W64_ROOT` set to the folder it's started from, it should stay there. Check.
- **Paths.** A drive letter is dropped (`Z:\Users\me\x.cpp` is `/Users/me/x.cpp`), except `C:\daisy`, which is
  `W64_ROOT` (`w64/k32.c:250-259`). A bare `/Users/...` source file would be read by cl as a switch; relative paths
  and `/I/Users/...` are fine.
- **Output.** A line per library loaded (`w64/loader.c:333`) and `w64: ExitProcess(...)` (`w64/k32.c:610`) on stderr,
  every run. The exit code is kept.
- **The command line** is rebuilt from `argv` without Windows' quoting rules, and non-ASCII bytes become one UTF-16
  unit each (`w64/k32.c:604`).
- **Other programs** can't be started (`CreateProcessW`, `w64/k32.c:956`): no `/Zi` (`mspdbsrv.exe`), no `/MP`.
- **Temporary files** (cl's front end and code generator pass the program through `%TMP%`): check that compiles run
  at once get their own names.
- **Start-up.** The program runs on a second thread under a Cocoa loop (`exe_main.c:45`, `w64/user32.m:152`). Check
  that nothing shows in the Dock, and measure.

DAISY's converter already runs from the command line (`app/convert.sh`, `tools/daisy64.py`): the
app is a window over it. What may need DAISY's code is only what an environment variable or the tool can't do.

### What decompdecomp would change (for the PR brief)

- `configure.py`: `msvc()` (`:79-97`) finds `<version>/Bin/CL.EXE`; it would prefer `<version>/HostMacArm64/cl` on an
  Apple silicon Mac with a passing stamp. `runner()` (`:105-122`) would give it no `--wine`.
- `compile.py`: with no runner it runs the compiler directly with Unix paths (`:128-135`, `:154-155`); for this one it
  would also set `W64_ROOT` and leave DAISY's lines out of the output (`:139-153` does the like for wine).
- The wine checks before a build (`scratch.py:3143`, `check_wine` `:2798-2814`, `wine.needed()`) would not ask for
  wine for a version that has a working `HostMacArm64`.
- Not the kits: a user's own copy is used only for a build the packs lack (`scratch.py:603-617`, the test at `:611`),
  and 14.16 is in the packs (`scratch.py:102-107`). The pack's folder is the place.
- Check what reinstalling or updating the pack does to a `HostMacArm64` folder inside it (`toolchains.py`'s install).

## What to do

On the user's Apple silicon Mac, in `~/tmp/decomp-PC/prs/48-visual-cpp-2017-native-on-macos-with-daisy`. Log each run
with `script`. Commands for the user must work in csh. Stop and report at each gate.

1. **Get `MyCL`.** From the pinned download, extract `bin/Hostx64/x64` (keeping `1033/`) into `MyCL/`; check the
   archive's sha256 against `toolchains.toml:1164`.
2. **Convert it** with DAISY from the command line (find what `app/convert.sh` runs for a 64-bit program; `--arch
   arm64`). Write the commands down so the tool can repeat them. Record DAISY's version, the time, the size.
3. **One file.** Compile one of the test project's sources with `MyCL` under `W64_STRICT=1`, `W64_MISSING=1` and `W64_ROOT`
   set to the project folder, the way `compile.py` would. **Gate:** list every missing function it calls. If cl can't
   produce an object, find out why and stop there.
4. **The 10 samples** (a quick check before the big one; no real game's code or name): C arithmetic with a jump table
   and 64-bit math; floating point; string literals and inline `memcpy`/`memset`; classes with virtuals and multiple
   inheritance; `try`/`catch` with destructors; templates and `std::vector`/`std::string`; static locals, global
   constructors, RTTI; `#include <windows.h>`; intrinsics; a few hundred generated functions with lambdas. Plus a
   negative control: one file with an error, one with a warning (messages and exit codes must match). Compile each
   with: the pack's `Hostx86/x64` under wine, `Hostx64/x64` under wine, and `MyCL`.
5. **Compare.** A small standard-library Python script that reads two COFF objects and names what differs: the
   header's time stamp, each section's bytes, relocations, symbols, strings, and the `.debug$S` records (`S_OBJNAME`
   is the object's full path). Try `/Brepro` (cl 19.16 should take it) to fix the time stamp; otherwise the script
   ignores it. Use the same path spelling in every run. Put the script in `~/tmp/decomp-PC/fix-briefs/repro/` (the tool
   will need it). `llvm-readobj --sections --relocations --symbols --codeview` is a second opinion.
6. **The real test: the test project.** Its `build/<version>/src/auto/` holds the objects wine's `cl` made (after
   `names.py`). Build every source again with `MyCL` through `compile.py` without `--wine`, into a separate folder
   (never over the project's own build), and compare each pair. Check whether its rebuild report counts any function
   as coming from the compiled sources: if not ("0 of them from C" in the project read for this brief), its
   "identical" says nothing about the compiler, and only the object compare does. In what you write, name objects by
   their address-based file names (`text_<address>.obj`) and give counts, never the game's symbols or code.
7. **Gate:** every object identical apart from the time stamp. Each difference found is a finding: which file,
   which section, and whether `Hostx64/x64` under wine shows it too (the host) or only `MyCL` (DAISY).
8. **Measure** the test project's build: wall time with ninja's default jobs, wine against `MyCL`.
9. **Check for game names** in everything in the work directory (see "Game names"), then **write the briefs**: the
   in-between tool (its steps, where its stamp lives, what it compares), the decompdecomp PR (above, corrected by what
   was found; 64-bit only), and a DAISY PR only for what neither an environment variable nor the tool
   can handle (likely candidates: the C runtime functions, `w64/crt.c`, if 3 or 6 show they matter).

## Questions the write-up answers

- Does `MyCL` compile? Which missing functions does it call, and do they change any output?
- Are `Hostx64/x64` and `Hostx86/x64` (both under wine) identical on the test project? Is `MyCL`?
- Does `/Brepro` work, or does the compare ignore the time stamp?
- Which environment variables does the tool or `compile.py` set, and what output does it filter?
- How much faster or slower than wine is it?
- Is `HostMacArm64` the right name and place, and does a pack reinstall keep it?

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
