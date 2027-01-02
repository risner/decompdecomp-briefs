# 53: each Visual C++ that decompdecomp offers also has its static runtime libraries, and the headers it lacks

Severity: medium (it enables briefs 50 and 51; no bug). Read 00-README.md first for setup and the deliverables. Line
numbers here are at `5182113` (main on 2026-12-09). Comes from study 39
(`~/tmp/decomp-PC/prs/39-library-functions-named-by-ghidra-function-id/39-library-functions-named-by-ghidra-function-id-study.md`).
Branch: `feat/visual-cpp-runtime-libraries`.

## The problem

This is the first step of what issue #299 asks for (brief 51 is the second).

A PC game links in the static C/C++ runtime of the Visual C++ that built it, and often MFC or ATL. Two pieces of work
need those libraries, exactly as that Visual C++ shipped them:

- brief 51: matching a game's library functions byte for byte against them (`consoles/xbox/xdklib.py`'s matcher,
  shared with PC), which gives exact names, service packs Ghidra's databases don't cover, and small functions;
- brief 50 and anyone checking a library matcher: test programs built with the runtime linked in and a map, the only
  way to count right and wrong matches (study 39 built five).

decompdecomp's packs don't install them. Each pack keeps only a version's `Bin` and `Include`
(`src/decompnet/toolchains.toml`, the `keep` entries). Study 39 had to bring the archives over from the user's
`.downloads` folder to get them.

What the archives the packs already download hold (study 39 checked 8.0, 9.0 SP1, 10.0 SP1, 14.16 and the Windows 10
SDK by unpacking them; the 6.0 to 10.0 SP1 rows were checked again by unpacking every archive on 2026-12-23):

| Pack, version (`toolchains.toml`) | Archive | Static runtime in it | Release libraries' size |
|---|---|---|---|
| `msvc` 6.0 (:1029-1056) | `OmniBlade/decomp.me` `msvc6.0.tar.gz` | none (no `Lib` folder) | — |
| `msvc` 7.0 | `roblabla/MSVC-7.0-Portable` | none (no `.lib` file at all) | — |
| `msvc` 7.1 | `OmniBlade` `msvc7.0.tar.gz` (holds 7.1) | MFC and ATL only (`nafxcw`, `uafxcw`, `atls`, all in `MFC/lib`), no C runtime; already installed, as this part has no `keep` | 35 MB |
| `msvc2005` 8.0 (:1072) | `widberg/msvc8.0` | `libcmt`, `libcpmt`, `nafxcw`, `uafxcw`, `atls` | 52 MB |
| `msvc2005` 8.0 SP1 (:1078) | `Drahsid/ffxiv_msvc8.0sp1` | none (only pieces of the C runtime's own build, in `crt/src`) | — |
| `msvc2005` 9.0 (:1084) | `archaic-msvc/msvc900` | `libcmt`, `libcpmt`, `nafxcw`, `uafxcw`, `atls`; x64 ones too (`lib/amd64`) | 55 MB (x64: 63) |
| `msvc2005` 9.0 SP1 (:1090) | `Marvisak/msvc900_sp1` | `libcmt`, `libcpmt` (no MFC or ATL) | 15 MB |
| `msvc2005` 10.0 (:1096) | `archaic-msvc/msvc1000` | `libcmt`, `libcpmt`, `nafxcw`, `uafxcw`, `atls` | 151 MB |
| `msvc2005` 10.0 SP1 (:1102) | `archaic-msvc/msvc1000_sp1` | `libcmt`, `libcpmt`, `nafxcw`, `uafxcw`, `atls` | 154 MB |
| `msvc2015` 14.16, 14.16-x64 (:1147) | `ojdkbuild/tools_toolchain_vs2017bt_1416` | `libcmt`, `libcpmt`, `libvcruntime`, x86 and x64 (no MFC) | 36 MB |
| `winsdk-10.0.17763` (:1124-1135) | `ojdkbuild/tools_toolchain_sdk10_17763` | `libucrt` x86 and x64 (2015+'s C runtime) | 129 MB |

The libraries are large because they carry debug information. The debug variants (`libcmtd` and the like) roughly
double each figure. MFC is most of it: 10.0 SP1's `nafxcw` and `uafxcw` are 127 MB of its 154.

These are libraries to match and link with. The runtime **DLLs** that `cl.exe` itself needs to start are brief 44's.

## The headers

A project's build does use the packs' headers: `cl.exe` searches the project's `include/`, then the version's `Include`
(and for 14.16 the Windows 10 SDK's). Checked on 2026-12-23 at `33510fe`: each pack version extracted with
`toolchains._extract` and its `keep`, then a file including each header compiled through wibo 1.2.0.

| Version | Compiles | Missing |
|---|---|---|
| 6.0 | C, C++, `windows.h`, `ddraw.h`, `dsound.h`, `dinput.h`, `GL/gl.h` | `atlbase.h`, `afxwin.h` (installed in `ATL/Include` and `MFC/Include`, which the build doesn't search) |
| 7.0 | the same, and `d3d8.h`, `xmmintrin.h` | `atlbase.h`, `afxwin.h` |
| 7.1 | C, C++, `xmmintrin.h` | **`windows.h`** and every Windows and DirectX header; `atlbase.h`, `afxwin.h` (installed in `MFC/include`, not searched) |
| 8.0, 8.0SP1 | C, C++, `windows.h`, `GL/gl.h`, `xmmintrin.h` | `ddraw.h`, `dsound.h`, `dinput.h`, `d3d8.h`, `d3d9.h`; `atlbase.h`, `afxwin.h` |
| 9.0, 9.0SP1 | the same, and `ddraw.h`, `d3d9.h` | `dsound.h`, `dinput.h`, `d3d8.h`; `atlbase.h`, `afxwin.h` |
| 10.0, 10.0SP1 | not checked: they need the pack's `msvcp100.dll`, whose host was blocked | `d3d8.h`; `atlbase.h`, `afxwin.h` (seen in the files) |
| 14.16, 14.16-x64 | not checked: they need wine | not checked |

- **7.1 without `windows.h` is the one that matters most:** a 7.1 game's file that includes it can't compile. Its archive
  has no Windows SDK. 7.0's `Include` has one of about the same time: find out whether 7.1 compiles against it, and
  whether its declarations are the ones 7.1's own SDK had. Until then a project declares what it needs itself.
- **MFC and ATL:** the 8.0, 9.0, 10.0 and 10.0SP1 archives have `atlmfc/include`, which `keep` drops. The 8.0SP1 and 9.0SP1
  archives have none; RTM's differ from SP1's, so don't mix them without asking.
- **DirectX:** only 7.0 has `d3d8.h`, and no 2005 or 2008 version has `dsound.h` or `dinput.h`: games took them from the
  separate DirectX SDK, which no pack brings.
- No version's `keep` folders overwrite each other's files: the SDK's and Visual C++'s headers have no name in common in
  2005 to 2010.

## What to find out first (a short study inside the PR; stop and ask at the end of it)

1. The headers' "not checked" cells, and which missing headers real projects need. Ask the user which to add: MFC and
   ATL's are `keep` entries and search folders, `windows.h` for 7.1 needs a choice of SDK.
2. Whether games use the debug runtime. A shipped game rarely does, but some ship debug builds. If none of the user's
   projects do, keep release libraries only.
3. What a matcher needs from a library: only each member's code, relocations and symbol names (`xdklib.members`,
   `code_sections`). A derived file of those (patterns, as `xdklib._pattern` builds them in memory) is a fraction of
   the size, and is made on the user's computer from the libraries they downloaded, never shipped. Weigh keeping the
   `.lib` files against keeping that file: the `.lib` files also serve test programs, which need to link.
4. The gaps: 6.0, 7.0 and 7.1's C runtime and 8.0 SP1 have no source the packs use. Don't look for new download
   sources: a user's own Visual C++ copy (`kits/visualcpp.py`, `kits.folders`) supplies them, and the PR only finds
   them there.

## What to do (once the user has chosen from the study's answers)

- **Keep the libraries the user chose** in each pack version, as a `Lib` folder beside `Bin` and `Include`: new `keep`
  entries in `toolchains.toml`, file by file (`"VC/lib/libcmt.lib" = "Lib/libcmt.lib"`), so only the chosen
  libraries are kept. For 14.16 and 14.16-x64, each its own architecture's (`lib/x86`, `lib/x64`), plus the matching
  `libucrt.lib` from the SDK archive (a `winsdk-10.0.17763` `keep` into the version's `Lib`, or the SDK's own folder
  that `includes.txt`'s way names). Installed packs get the folder on their next install. The archive is already in
  `.downloads`, so nothing is downloaded again: check that `install` re-extracts a part whose `keep` changed.
- **One function that answers "where are version X's runtime libraries"**: the pack's `Lib`, else the user's own copy
  of that build (its `lib`, `atlmfc/lib`, `MFC/lib`, `ATL/lib`, and from 2015 the Windows Kits' `ucrt`), else none.
  Brief 51 calls it, so put it where both PC and Xbox code reach it (for example `kits/visualcpp.py` or
  `toolchains.py`).
- **Setup says what is missing**: a version without its runtime libraries still builds games (only matching and test
  programs need them). The Compilers & tools page says so for that version, in one line, with what to do (a copy of
  your own Visual C++ of that build).
- **Add the headers the user chose**, in the same `keep` entries, and make the build search them after `Include`: the
  packs' `includes.txt` (`toolchains.py`) already names more folders for a version. A pack changed this way installs again.
- **Document it in `docs/VISUAL-CPP.md`**, in a new section after "The builds decompdecomp has". That page is about PC
  games only, so give the Xbox one short paragraph that says where it differs. The section says:
  - for each step (import, compile, compare, rebuild, the link-time-code-generation harness), which headers, libraries and
    DLLs it uses. Compiling makes objects only, comparing reads them, and `ninja rebuild` runs no linker. The harness
    links with `/NODEFAULTLIB` and stubs of its own (`tools/ltcg.py`). `/MD` changes the code but loads no DLL;
  - for each version: its headers and what it lacks, its static libraries, and the runtime DLLs its `cl.exe` needs on
    Windows (brief 44's table, as it stands by then). wibo has the older runtimes built in on Linux and macOS;
  - for the Xbox: the XDK is the user's own, and what it's used for (brief 51).
  Write only what was checked, and say what wasn't.
- **License**: the packs' archives and terms are unchanged, and decompdecomp ships nothing new. Say so in `PR.md`.

## How to reproduce

Install `msvc2005` and look in `~/Library/Application Support/decompnet/toolchains/msvc2005/8.0`: `Bin` and `Include`,
no `Lib`, although the archive in `.downloads` holds `lib/libcmt.lib`.

## Tests

- `toolchains.toml`'s new `keep` entries name files that exist in each archive (a test reading the archive's file
  list, as the existing pack tests do if they do; otherwise one marked to run only where the archives are present).
- The lookup function: a pack version with `Lib`; one without but with a user's copy of that build; one with neither.
- Setup's line appears for a version without libraries and not for one with them.
- Where the packs are installed: each version compiles a file with the C and C++ headers, and one with `windows.h`, beside
  `tests/test_pc.py`'s `test_each_visual_cpp_of_the_pack_compiles_on_this_computer`. It fails for 7.1 today.

Commands: as 00-README.md, with the toolchain and kit tests (`tests/test_toolchains.py`, `tests/test_kits.py`, or
whatever covers `toolchains.install` and `kits`) as the relevant tests.

## Not in this brief

The runtime DLLs the compilers and tools need on Windows: brief 44.

Other consoles' runtime libraries (CodeWarrior's MSL and runtime for GameCube, Wii and DS; the PS2 and PSP SDKs;
libultra): the same idea, but none of their packs carry them, and they are the users' own SDKs (`kits/`). That is brief
30's (CHARM) work and ROADMAP.md:692's.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
