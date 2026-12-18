# Study 54: Visual C++ 2017's 32-bit compiler (14.16) as a native arm64 Mac program (DAISY), after study 48

Severity: feature study (not a bug). Read 00-README.md first for setup. **Depends on study 48**: start only after 48
passed its gates, and read its write-up and the briefs it wrote first. This brief is 48 again for the pack's other
compiler: everything 48 settled (the in-between tool, the `HostMacArm64` folder and its stamp, the comparison script in
`~/tmp/decomp-PC/fix-briefs/repro/`, how `compile.py` runs a converted compiler, `/Brepro` or not, the missing C runtime
functions) is reused here, not worked out again; this brief covers what is different. decompdecomp line numbers are at
`19328fd` (upstream main on 2026-12-10); DAISY's at `ad7f83d` (nullmoth/daisy main on 2026-12-09). The research behind
this brief was shallow, and written before 48 ran: expect errors, and correct them.

Deliverable: not a diff. In the work directory:
- `54-visual-cpp-2017-32-bit-native-on-macos-with-daisy-study.md`: what was run, what came out, the answers to the
  questions below;
- the logs (`script`) and the 32-bit samples;
- what the briefs 48 wrote need for this compiler: amendments to them, or one new brief per PR-sized step if an
  amendment won't do.

## Why this is its own brief

- 48 is 64-bit only (`14.16-x64`). 49 is the 32-bit compilers wibo runs (Visual C++ 6.0-2010). The 2017 pack's
  32-bit compiler, `14.16`, is in neither: it runs through wine like `14.16-x64`, not wibo (`toolchains.toml:1137-1161`,
  `wine = true`; wibo can't run 2015 or newer, `kits/visualcpp.py:32`).
- It is the compiler decompdecomp picks for a 32-bit game built by Visual C++ 2017 (`RICH_BUILDS`,
  `consoles/pc/scratch.py:95-97`, `("14.1", 27027): "14.16"`).
- It needs no DAISY 32-bit route (49's risk): Microsoft ships a **64-bit** `cl.exe` that makes 32-bit code,
  `bin/Hostx64/x86`, in the same download. It goes through DAISY's 64-bit route, as 48's does. It is the compiler the
  user converted first (its log: `cl.exe at 0x140000000`, banner "for x86").

## Scope

- **In:** the `msvc2015` pack's `14.16` (cl 19.16.27027.1, 32-bit target); `Hostx64/x86` converted by DAISY's 64-bit
  route on the user's Apple silicon Mac; identical output against the pack's compiler under wine; speed; what 48's tool
  and decompdecomp change need for a second version folder.
- **Out:** DAISY's 32-bit route (49's); the 64-bit target (48's); Windows itself (brief 45 checks the pack on Windows:
  its results, if there, are a ground truth for this one too); `link.exe` and link-time code generation; debug
  information; everything 48 put out of scope.

## Game names

As 00-README.md and `test-games/README.md` say: no game's name or files in anything delivered; games are called by
their test names ("test game B"), objects by their address-based file names. Before handing over, search every file in
the work directory for the projects' folder names and the games' program names (`test-games/README.md` lists them).

## Where things stand (read in the code and the download; not yet run)

- **The pack's compiler.** `14.16/Bin` is Visual C++'s `bin/Hostx86/x86` (`toolchains.toml:1160`): a 32-bit `cl.exe`
  making 32-bit code. It stays the reference, run under wine as decompdecomp runs it; it is not converted.
- **`MyCL32`** is `bin/Hostx64/x86` from the same pinned download (`toolchains.toml:1157-1158`, sha256
  `f5e906cb...3358ac1`). Its folder has `cl.exe`, `c1.dll`, `c1xx.dll`, `c2.dll`, `1033/`, `vcruntime140.dll`,
  `msvcp140.dll` (and `_1`, `_2`), but **not** `mspdb140.dll`, `mspdbcore.dll` or `msobj140.dll`: those are in
  `bin/Hostx64/x64`. The pack does the same for its 64-bit compiler, copying them in from another folder
  (`toolchains.toml:1166`). Whether cl needs them without debug information is 48's finding; if it does, copy the
  three from `Hostx64/x64` into `MyCL32` before converting, since DAISY builds in only what is in the folder it
  converts (`tools/daisy64.py:97-117`). The user's first conversion was of the folder as it is: check whether that is
  why anything failed.
- **Two questions, kept apart, as in 48:** does `Hostx64/x86` under wine make the same objects as the pack's
  `Hostx86/x86` under wine (Microsoft's two builds of one compiler), and does `MyCL32` make the same as `Hostx64/x86`
  under wine (DAISY)?
- **What 32-bit code adds.** Things the 64-bit samples couldn't test: inline `__asm`; x87 floating point
  (`/arch:IA32`) beside the default SSE2; `__thiscall`, `__fastcall`, `__stdcall`; 64-bit integer math through helper
  calls (`_allmul`, `_alldiv`); `/Oy-` (frame pointers), which many 32-bit games' files need (`file_flags.json`).
- **decompdecomp's side** is 48's change applied to a second version folder: `msvc2015/14.16/HostMacArm64/cl` beside
  `msvc2015/14.16-x64/HostMacArm64/cl`. Check that 48's design takes a second folder without new code, and that each
  folder's stamp is checked on its own.

## Test corpus

**Test game C** is a 32-bit Visual C++ 2017 game (`test-games/README.md`: linker 14.16, Rich header build 27027, so
decompdecomp picks `14.16` for it). Use it as 48 used game B: import it into a PC project if the user hasn't yet (ask
for the project's folder first), and compile its project's sources with the three compilers below. Add to it:

1. **48's samples, made 32-bit**, with the additions above (inline `__asm`, x87, the calling conventions).
2. **Test game B's sources, compiled for x86.** Its project's `src/` holds thousands of real C++ files (Ghidra's
   drafts, written for 64-bit). Compile each with the pack's `14.16` under wine, `Hostx64/x86` under wine, and
   `MyCL32`, with the project's flags, into separate folders outside the project (never over its build). Many may not
   compile for 32 bits: an error is a result too, and must be the same error, with the same exit code, from all three.
3. **Open-source C and C++** (no game code): for example SQLite's amalgamation, Lua and zlib, fetched by the agent
   (pinned versions), compiled with the project's flags and with `/Oy-` and `/arch:IA32`.

Each object is compared with 48's script. Name objects in what you write by source file and address-based names only.

## What to do

On the user's Apple silicon Mac, in `~/tmp/decomp-PC/prs/54-visual-cpp-2017-32-bit-native-on-macos-with-daisy`. Log
each run with `script`. Commands for the user must work in csh. Stop and report at each gate.

1. **Get `MyCL32`**: `bin/Hostx64/x86` from the pinned download (check the sha256), plus, if 48 found them needed,
   the three debug DLLs from `bin/Hostx64/x64`. Write down exactly what went in.
2. **Convert it** the way 48's tool does (`--arch arm64`), into `HostMacArm64` layout. If 48's tool exists by then,
   use it, and note what it needed changing for this folder.
3. **One file**, under `W64_STRICT=1` and `W64_MISSING=1`, as 48 did. **Gate:** list any missing function called that
   48 didn't already meet. If cl can't produce one object, find out why and stop.
4. **The corpus** (above): the pack's `14.16` under wine, `Hostx64/x86` under wine, `MyCL32`. **Gate:** every
   object identical apart from what 48's compare ignores, and the same errors for files that don't compile. A
   difference is a finding: which file, which section, and whether `Hostx64/x86` under wine has it too (Microsoft's)
   or only `MyCL32` (DAISY's).
5. **Measure**: one file at a time and the whole corpus with ninja's default jobs, wine against `MyCL32`.
6. **Check for game names**, then **amend or write the briefs**: what the in-between tool needs for `14.16`, whether
   decompdecomp's change (48's PR brief) covers a second folder as is, and a DAISY change only for what neither an
   environment variable nor the tool can handle.

## Questions the write-up answers

- Does `MyCL32` compile, and does it need the debug DLLs copied in?
- Are the pack's `Hostx86/x86` and `Hostx64/x86` identical under wine? Is `MyCL32`?
- Does 32-bit code (inline `__asm`, x87, the calling conventions, `/Oy-`) find anything 48's 64-bit tests couldn't?
- Does 48's tool and decompdecomp change take `14.16` as a second folder without new code?
- How much faster or slower than wine is it?

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
