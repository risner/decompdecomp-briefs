# Study 49: Visual C++ 6.0 to 2010 as native arm64 Mac programs (DAISY's 32-bit route), against wibo

Severity: feature study (not a bug). Read 00-README.md first for setup. **Depends on study 48**: start only after 48
passed its gates, and read its write-up and the briefs it wrote first. Whatever 48 settled (the in-between tool, the
plugin folder and its name, the stamp file, the comparison script in `~/tmp/decomp-PC/fix-briefs/repro/`, how `compile.py`
runs a converted compiler) is reused here, not worked out again. decompdecomp line numbers are at `5182113` (upstream main
on 2026-12-07); DAISY line numbers are at `ad7f83d` (nullmoth/daisy main on 2026-12-09). The research behind this brief
was shallow, and written before 48 ran: expect errors, and correct them.

Deliverable: not a diff. In the work directory:
- `49-wibo-compilers-native-on-macos-with-daisy-study.md`: what was run, what came out, the answers to the questions
  below, and a table per compiler (converts / compiles / identical / speed against wibo);
- the logs (`script`) and any new samples;
- one brief per PR-sized step the results support: what the in-between tool needs for these compilers, the
  decompdecomp change, and a DAISY PR only if one is needed.

## Why

On macOS, decompdecomp runs the PC packs' 32-bit compilers through wibo, and wibo's macOS build needs Rosetta 2 on
Apple silicon (`toolchains.toml:795-800`, `rosetta = true`). That covers most PC games: Visual C++ 6.0 to 2010
(`msvc`, `toolchains.toml:1029-1056`; `msvc2005`, `:1064-1116`). Apple has said macOS 27 is the last release with full
Rosetta 2 (https://www.macrumors.com/2025/06/10/apple-to-phase-out-rosetta-2/). Study 48 tests DAISY's 64-bit route on
a 64-bit-hosted compiler. These compilers are 32-bit programs only, so they need DAISY's 32-bit route, which converts
a 32-bit Windows program to arm64 (`tools/build.py`, `runtime/`, `docs/ARM64.md`).

Two questions: do the converted compilers make the same objects as wibo does, and are they faster or slower?

## Scope

- **In:** the `msvc` pack (6.0, 7.0, 7.1) and the `msvc2005` pack (8.0, 8.0 SP1, 9.0, 9.0 SP1, 10.0, 10.0 SP1), each
  version's 32-bit `cl.exe` (the `into` folders, `toolchains.toml:1039-1116`), converted with DAISY's 32-bit route on
  the user's Apple silicon Mac; identical output; speed against wibo; what 48's tool and decompdecomp change need for
  them.
- **Out:** the other packs wibo runs (CodeWarrior for GameCube, Wii, DS, PS2 and PSP, the PS2's ee-gcc 2.95, pspsnc,
  sjiswrap): a later study if this works. Visual C++ 2017's 32-bit target (`14.16`, run through wine; check whether
  48 covered it). The user's own copies (`kits/visualcpp.py`). `link.exe`, debug information, Intel Macs, Linux,
  FreeBSD. The license (decided in 48).

## Game names

As in 48 and 00-README.md: no game's name or files in anything delivered. Call each project used "test project A",
"test project B"; don't copy their sources, objects or programs into the work directory; name objects by their
address-based file names; and before handing anything over, search every file in the work directory for the projects'
folder names and the games' program names and remove them.

## Where things stand (read in the code; not yet run)

### DAISY's 32-bit route is not its 64-bit route

Study 48 learned how DAISY's 64-bit runtime (`w64/`) behaves on a command line. The 32-bit runtime (`runtime/`) is
separate code and behaves differently. Check each of these first; any one may need a DAISY change that 48 didn't:

- **Paths stay inside DAISY's folder.** `win2host` (`runtime/support.c:57-73`) maps `C:\` to DAISY's root
  (`PE2_ROOT`, else the folder beside the app, `runtime/loader.c:900-921`), any other drive to `<root>/drive_<letter>`,
  and a Unix-style `/Users/...` path that isn't already under the root to `<root>/Users/...`. So neither the `Z:`
  paths wine uses nor the Unix paths `compile.py` gives wibo reach the project. Try `PE2_ROOT=/`, so that `C:\Users\...`
  is `/Users/...`; then see what breaks (the program's own files are in `<root>/data`, `loader.c:922`).
- **Its current folder is its own.** It starts at `C:\data` (`runtime/k32_files.c:40`), not the folder it was started
  from, so relative paths (ninja gives `src/...`, `build/...`) don't reach the project either.
- **Temporary files** all go to one `C:\TEMP` (`runtime/k32_files.c:96-97`): with compiles run at once, check that
  names don't collide.
- **Missing functions** print `pe2: <name> is not implemented yet (returned ..., the program goes on)` and carry on
  (`runtime/loader.c:130-150`), like 48's `w64:` MISSING lines.
- **The command line** is rebuilt with quotes only around arguments with spaces (`runtime/k32_core.c:622-628`).
- **Other programs** can't be started (`CreateProcessA`, `runtime/k32_core.c:534`). Visual C++ 6.0 and later load
  their front end and code generator as DLLs (`c1.dll`, `c1xx.dll`, `c2.dll`), so this shouldn't matter. Check.
- **Exit** is quiet unless `PE2_TRACE` is set (`runtime/k32_core.c:526-532`). Better than the 64-bit runtime.

### The compilers

- Each version folder's `Bin` holds `cl.exe`, `c1.dll`, `c1xx.dll`, `c2.dll` and the version's runtime and debug
  information DLLs. Check which each one has and needs: Visual C++ 6.0's `msvcrt.dll` (DAISY supplies its own
  `msvcrt`, as the 64-bit route does), 7.0 and 7.1's `msvcr70.dll`/`msvcr71.dll` and `mspdb70.dll`/`mspdb71.dll`,
  2005 to 2010's `msvcr80`/`90`/`100` (2005 and 2008 find theirs through a side-by-side manifest; check how the packs
  lay that out and whether DAISY follows it). DAISY's 32-bit converter finds a program's libraries by file name in
  its folder and the folders below (`tools/build.py:14-25`, `lib_index`).
- decompdecomp runs them with `--wrapper <wibo>` (`configure.py:105-122`), and `compile.py` gives the compiler Unix
  paths (`compile.py:128-135`): relative `src/...` and `build/...`, absolute `/I/Users/...`.

### Test projects

Ask the user which of their 32-bit PC projects to use, and confirm each before using it: its compiler (`.decomp.wtf.json`'s
`compiler`, `MSVC_VERSION` in its `tools/configure.py`, and `config/<version>/file_compilers.json` for files built with
another), and that its objects are already built through wibo. Aim for at least one project per pack (one 6.0-7.1,
one 2005-2010). The 10 samples from 48 have 32-bit versions to make (inline `__asm` works here); add one C file in the
C89 subset 6.0 accepts.

## What to do

On the user's Apple silicon Mac, in `~/tmp/decomp-PC/prs/49-wibo-compilers-native-on-macos-with-daisy`. Log each run
with `script`. Commands for the user must work in csh. Stop and report at each gate.

1. **One compiler first: 7.1** (or whichever version the user's largest 32-bit project uses). Convert its `Bin` with
   DAISY's 32-bit route, `--arch arm64`. Write the commands down so 48's tool can repeat them.
2. **One file.** Compile one source of the test project with the converted `cl`, trying `PE2_ROOT` settings and path
   spellings until it reads the source and headers and writes the object where `compile.py` expects. **Gate:** if no
   setting gets there, find out which DAISY change would (likely `win2host` and the starting folder) and stop: that is
   the finding, and the DAISY PR brief.
3. **The samples**, with wibo and with the converted `cl`, compared with 48's script.
4. **The test project.** Build every source of its version with the converted `cl` into a separate folder (never over
   the project's own build) and compare each object with the one wibo made. **Gate:** identical apart from the time
   stamp (cl 6.0-10.0 have no `/Brepro`: the script ignores the time stamp). A difference is a finding: which file,
   which section.
5. **Speed.** One file at a time (start-up: wibo is a small loader; DAISY's program is large) and the whole build with
   ninja's default jobs, wibo against DAISY. Both on the same Mac, nothing else running.
6. **The other versions**, each through 1, 2 and 3; 4 for those the user has a project for. Record per version:
   converts, compiles, identical, speed.
7. **Check for game names** in everything in the work directory, then **write the briefs**: what 48's tool needs for
   these packs (the 32-bit route's commands, its environment variables), the decompdecomp change (where `configure.py`
   and `compile.py` choose the converted `cl` over wibo, building on 48's), and a DAISY PR only for what neither an
   environment variable nor the tool can handle.

## Questions the write-up answers

- Can DAISY's 32-bit runtime read and write files where `compile.py` puts them, with an environment variable alone?
- Which versions convert, which compile, which are identical?
- Which missing functions do they call, and do they change any output?
- Is a converted compiler faster or slower than wibo under Rosetta, per file and per build? Is the difference worth
  the change, if both are identical?
- Does 48's in-between tool and plugin folder fit these packs as they are, or what changes?

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
