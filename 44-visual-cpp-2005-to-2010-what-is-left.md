# Study 44: Visual C++ 2005-2010 games, what's left: exception stubs, and the runtime DLLs the tools need on Windows

Severity: feature study (four checks, each may become a PR or nothing). Read 00-README.md first for setup and the
deliverable. Line numbers here are at `5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per
PR-sized step (00-README.md, "Deliverables").

ROADMAP.md, "What 2005-2010 still lacks", lists four things. Two have briefs of their own: telling an RTM game from an
SP1 one (brief 47) and the linkers under wibo (brief 85, with wibo 1.3.0). This study is the other two, and two more
checks of the same kind: items 3 and 4.

## What to find out

1. **The `__CxxFrameHandler3` stub rules on games with C++ exceptions.** They've been tried on a game rebuilt with
   2010's tools (6,583 stubs found) and on a 2005 game without exceptions (none). On a real 2005-2010 game with
   exceptions (the user's own, read only): are all its EH stubs and funclets set aside, and does the rebuild stay
   identical?
2. **The `msvc2005` pack on a Windows computer.** The compilers need their C runtime (msvcr80, msvcr90 through
   side-by-side manifests, msvcr100), which wibo has built in. On the user's Windows machine: does each 2005-2010
   cl.exe start, compile the demo, and match? "What each cl.exe imports" below says what to expect.
3. **The other Windows programs decompdecomp downloads.** Which of them need a Visual C++ runtime that isn't beside
   them ("The other tools" below has the ones checked so far)? Go through every `toolchains.toml` part that Windows
   installs, every console's.
4. **The Xbox on Windows still says the pack's 7.1 can't start.** Is that out of date ("The Xbox's 7.1" below)?

## What each cl.exe imports

Read on 2026-12-23 from the import tables and manifests of the archives the packs pin, at `33510fe`. Nothing was run on
Windows. decompdecomp's code names none of these DLLs: `project_template/tools/compile.py:137` starts `cl.exe`, and
Windows loads them. Each compiler needs its own: a newer runtime doesn't stand in for an older one, except from 2015
on, where all share the `140` names. All are x86, on 64-bit Windows too.

| Version | `cl.exe` and its passes import | In the pack's `Bin` on Windows |
|---|---|---|
| 6.0 | `msvcrt.dll` | not needed: part of Windows |
| 7.0 | `msvcr70.dll` | yes |
| 7.1 | `msvcr71.dll`, `msvcp71.dll` | yes, from the archive the `mwcc` pack pins (`toolchains.toml:1095-1100`) |
| 8.0, 8.0SP1 | `msvcr80.dll`, `msvcp80.dll`; both ask for `Microsoft.VC80.CRT` 8.0.50608.0 | **no** |
| 9.0, 9.0SP1 | `msvcr90.dll`, `msvcp90.dll`; both ask for `Microsoft.VC90.CRT` 9.0.21022.8 | **no** |
| 10.0, 10.0SP1 | `msvcr100.dll`, `msvcp100.dll` (no manifest needed) | **only `msvcp100.dll`** (`toolchains.toml:1150-1159`) |
| 14.16, 14.16-x64 | `vcruntime140.dll`, `msvcp140.dll` | yes |

Leads for a fix, none tried:

- **2005 and 2008:** the RTM archives hold the x86 DLLs with a manifest of exactly the version asked for:
  `redist/x86/Microsoft.VC80.CRT` in `widberg/msvc8.0`, `VC/redist/x86/Microsoft.VC90.CRT` in `archaic-msvc/msvc900`.
  The packs' `keep` drops them. A `keep` entry could put that folder in `Bin` for RTM and SP1 both, with no new
  download. Find out where Windows looks for it: the passes (`c1xx.dll`...) have manifests of their own.
- **2010:** neither 2010 archive has `msvcr100.dll`. See whether `compilers_20251118.zip`, which `msvcp100.dll` comes
  from, has it too (not checked: the host was blocked).
- **Microsoft's redistributables** in the Setup bundle (`packaging/windows/bundle.wxs`, which installs only .NET and
  WebView2) would cover every version, but not the portable app.

Test on a Windows computer without these runtimes. Games and Visual Studio install them, so on a developer's computer, and
perhaps on CI's, a missing DLL doesn't show. Look for them first in `C:\Windows\SysWOW64` and `C:\Windows\WinSxS`.

## The other tools

Read the same way. The app itself needs nothing: its bundled Python brings `vcruntime140.dll` and `vcruntime140_1.dll`.
That folder isn't on the PATH the app gives its tools (`packaging/windows/build.ps1`, `decomp-launch.pyw`), so these
don't find them there:

| Program | Imports | Architecture | Used by |
|---|---|---|---|
| `dtk.exe` | `vcruntime140.dll` | x64 | GameCube, Wii |
| `dsd.exe` | `vcruntime140.dll` | x64 | DS |
| `sjiswrap.exe` | `vcruntime140.dll` | x86 | GameCube, Wii |
| Ghidra's `pdb.exe` | `vcruntime140.dll`, `vcruntime140_1.dll`, `msvcp140.dll` | x64 | no use of it found in decompdecomp |

`objdiff-cli.exe`, `cloudflared.exe`, `uv.exe`, the PowerPC and PS2 binutils, and Ghidra's `decompile.exe` need none.
Not checked: CodeWarrior and the Xbox 360 compilers (`mwcc`, `mwccarm`, the PS2's and PSP's), SN's compilers, IDO and Arm's
GCC. Write a brief for each gap outside PC and Xbox.

## The Xbox's 7.1

`consoles/xbox/scratch.py:332-340`, `ROADMAP.md:753` and `tests/test_xbox.py`
(`test_on_windows_a_71_game_builds_with_the_xdks_own_copy_of_71`) say the `msvc` pack's 7.1 can't start on Windows because
`MSVCR71.dll` isn't in the pack, so an Xbox game needs the user's XDK there. The pack now has both DLLs, and
`tests/test_pc.py` (`test_each_visual_cpp_of_the_pack_compiles_on_this_computer`) covers it. If 7.1 starts on Windows
from the pack, all three are out of date, and an Xbox game no longer needs an XDK there to build.

For each: what's true today, what the fix is, and whether it's a PR, a ROADMAP edit, or nothing.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
