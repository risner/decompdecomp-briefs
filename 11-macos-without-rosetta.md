# Study 11: decompdecomp on Apple silicon once Rosetta 2 is gone

Severity: feature study (not a bug), with a deadline: macOS 28. Read 00-README.md first for setup. Line numbers are at `33510fe`
(upstream/main on 2026-12-22). Deliverable: `11-macos-without-rosetta-study.md` in the work directory (what was run, what came
out, and a way forward for each row of the table below), and one brief for each PR-sized step.

## The deadline

Apple: Rosetta works "on any Mac with Apple silicon using macOS 27 or earlier", and from macOS 28 only for certain older,
unmaintained games (in our words, from https://support.apple.com/en-us/102527 and
https://developer.apple.com/documentation/apple-silicon/about-the-rosetta-translation-environment, read 2026-12-23).

**Not known, and to be found out first:** whether that includes Rosetta for Linux virtual machines
(https://developer.apple.com/documentation/virtualization/running-intel-binaries-in-linux-vms), which is another feature. The
two pages above don't say. The app's Linux runner uses it.

## What needs Rosetta today

From the programs installed on an Apple silicon Mac, read with `file` on 2026-12-23:

| Tool | Consoles | Why |
|---|---|---|
| wibo (Intel only, 1.3.0 too) | GameCube, Wii, DS, PC and Xbox (Visual C++ up to 2010), PS2 (CodeWarrior, EE-GCC 2.95) | runs 32-bit Windows compilers on the processor itself |
| wine | PC (Visual C++ 2015 and 2017), games built with `/GL` | the Mac's wine is an Intel program |
| KMC GCC 2.7.2 and its binutils | N64 | the pinned Mac builds are Intel |
| the Linux runner (`linuxvm.py`) | PS2 (Sony's EE-GCC) | Intel Linux programs, through Rosetta in the VM |
| planned: brief 01 (PS4) | PS4 | LLVM's Mac build of Clang 5.0.2 is Intel too. Solved: an ARM64 build from source works (brief 04) |
| all PSP compilers (PR #471, brief 99) | PSP | wibo, and the Linux runner |

Already native: objdiff, dtk, dsd, binutils-mips, gc-wii-binutils, arm-gnu, agbcc, PS3's GCC, PS1's GCCs, the JDK and Ghidra.
Not looked at: IDO, and why the permuter's folder has one Intel Mac program.

So without Rosetta, only GBA, PS1 and PS3 would certainly still compile, and N64 with IDO if its Mac build is native.

## The ways out, to compare

1. **A native build of the same compiler.** Best where the source is public: KMC GCC. It worked for
   Clang 5.0.2 (brief 04): one line changed, the same bytes, five times as fast. It must give the same objects as the old build: see "Checks".
2. **Converting the Windows compiler to an arm64 program** (DAISY): studies 48, 49 and 54 cover Visual C++. This study only asks
   whether it could do CodeWarrior, which GameCube, Wii and DS need. Don't repeat them.
3. **An emulator in place of Rosetta.** QEMU runs Intel Linux programs in an ARM Linux VM: Lima, under the Colima the app
   already uses, supports it. wibo's Linux build could run there, so one runner might serve every console. It's
   slower: measure. On 2026-12-23 PS4's Clang ran much slower under Docker Desktop's QEMU than under Rosetta, but no
   times were kept. Agents compile thousands of times.
4. **wibo itself.** Ask what its maintainers plan before building anything. It runs the program's own instructions, so an ARM
   version would need an emulator inside. The user talks to them, not you.

## What to answer

- For each row: which way, how much work, and how long one compile takes against today.
- Which one step helps the most consoles? wibo, most likely, or a runner that replaces it.
- What should the app say to a user on macOS 28 until then? Today a missing Rosetta gives the `softwareupdate --install-rosetta`
  hint (`toolchains.py:356`, `wine.py:106`), which won't work there.
- Intel Macs aren't affected, but the project stops supporting them in August 2027 (`ROADMAP.md:990`).

## Checks

The same source must give the same bytes from the old and the new way, on many files and with each console's own flags. A pattern
that works: the C files of musl 1.2.5 (1,483 compile for the PS4), compiled by both and compared with `diff -rq`. For
other processors take the demo games and zlib (`projects/`).

## Links

- https://github.com/irina-exe/ARM-x86-Compatibility-Research (running Intel Linux programs with Lima and QEMU)
- https://stackoverflow.com/questions/75912343/how-to-use-dockers-rosetta-2-x86-64-emulation-when-building-a-docker-image-on-a

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
