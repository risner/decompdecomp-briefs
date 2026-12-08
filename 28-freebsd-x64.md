# Study 28: decompdecomp on FreeBSD (amd64), natively

Severity: feature study (not a bug). Read 00-README.md first for setup. Line numbers are at `906cf90` (main on
2026-12-04). Deliverable: not a diff yet. A short write-up of what was checked on a real FreeBSD machine, which of
the steps below are worth doing, and one brief per PR-sized step. The user has a FreeBSD 15 amd64 server to try
things on; nothing below has been run on FreeBSD yet.

## Scope

- **In:** FreeBSD 14 and 15 on amd64, running decompdecomp the way it runs on Linux today: FreeBSD's own Python,
  native FreeBSD builds of the tools, and FreeBSD's own wine for Windows programs. The main use is `decomp serve`
  on a server (the TUI in a terminal, the browser GUI through an SSH tunnel); the desktop window is a bonus.
- **Out:** FreeBSD's Linux binary compatibility (linuxulator, `linux64.ko`), so no prebuilt Linux programs; FreeBSD
  on ARM (see study 27); jails or Capsicum as a compiler sandbox (a later step at most).

## Where things stand

- **The host's name.** `toolchains.current_platform` (`toolchains.py:119-125`) uses `sys.platform` for anything that
  isn't macOS, Windows or Linux. FreeBSD 15's is `freebsd15`, so the host is `freebsd15-x86_64`, and a FreeBSD 14
  host would be named differently. `unsupported_cpu` (:128-136) looks only at the CPU, so it lets FreeBSD amd64
  start.
- **Toolchains.** Every part that lists `platforms` misses (`Toolchain.parts_for`, :96-99). A part without a list
  matches any host: the CodeWarrior and MSVC packs (`mwcc` :902, `mwccarm` :913, `msvc` :1029, `msvc2005` :1064,
  `msvc2015` :1147), `winsdk-10.0.17763`, `sjiswrap`, `dtk-template`, `decomp-permuter`. So Setup would offer those
  packs, but they need wibo or wine to run.
- **Code that tells Linux from the rest** by `sys.platform`. FreeBSD falls into the "else" branches, which assume
  Linux:
  - `app/agents.py:425-441` (`_proc_start`): macOS asks `ps -o lstart=`, everything else reads `/proc/<pid>/stat`.
    FreeBSD has no Linux-style /proc, so a helper's start time is always None there.
  - `app/agents.py:869-900` (`_strays`): macOS lists helpers with `ps eww -axo pid=,pgid=,command=`, everything else
    reads `/proc/*/environ`. On FreeBSD it finds no stray helper groups at all.
  - `limits.py:1-13`, `:41-64`, `:246-264`: memory caps are systemd scopes and `prlimit` on Linux, and a `ps`
    watchdog on macOS only (`CompilerMemoryWatchdog.__enter__`, `sys.platform == "darwin"`). FreeBSD has neither
    systemd nor `prlimit`, so builds and compiles there would run with no memory cap at all, as on Windows today.
  - `compiler.py:94-132`: the compiler sandbox is bwrap where it's installed, else none; `prlimit` for compiler
    limits (:28, :112). FreeBSD has neither, so like macOS: no sandbox, no per-compiler limits.
  - `app/tray.py:104-137`: Linux-only, so returns False on FreeBSD, which is fine.
  - `hostenv.py:13`: reads `/proc/sys/kernel/osrelease` for WSL. It's missing on FreeBSD, which is fine.
  - The macOS branches use BSD `ps` options that FreeBSD's `ps` also has (`-A -o pid=,ppid=,rss=`, `eww -axo`,
    `-o lstart=`), so most of them should serve FreeBSD as they are.
- **Desktop window:** `app/gtkwindow.py` (WebKitGTK 4.1 through PyGObject, `:21-23`). FreeBSD has packages for
  both. The hints for what to install are Linux distributions only (`app/window.py:41-48`).
- **Python packages:** `uv.lock` has no FreeBSD wheels. Everything with native code builds from its sdist:
  - capstone (CMake), pydantic-core, rpds-py, rabbitizer, crunch64 (Rust), pygfxd, cffi, pyyaml (C), and ninja,
    the Python package (CMake);
  - zstandard is only required on Linux and Windows (`pyproject.toml`), so not here.
  - uv's downloadable Pythons (python-build-standalone) have no FreeBSD builds, so it's the system's `python3.12`
    from pkg. Check that uv itself is in pkg/ports and that `uv sync` and `uv tool install` work with the system
    Python.
- **Releases and CI:** no FreeBSD release (Linux has .deb/.rpm/AppImage from `packaging/linux/build.sh`). GitHub
  Actions has no FreeBSD runner; `vmactions/freebsd-vm` runs a FreeBSD VM inside an Ubuntu job, and other projects
  use it for this (https://github.com/vmactions/freebsd-vm). A self-hosted runner on FreeBSD needs a runner that
  supports it; check before planning on that.

## What each tool would need

| Tool | Today | On FreeBSD amd64 |
|---|---|---|
| ninja, git | Python package / system | pkg `ninja` or the Python package built from source; git from pkg |
| objdiff-cli (:717), dtk (:750), dsd (:924) | prebuilt releases, no FreeBSD | build with cargo from the pinned tag (Rust from pkg); host the builds or build at install like a `git` tool |
| cloudflared | prebuilt | check pkg, else build (Go) |
| Ghidra (:823) + JDK (:846) | Ghidra's zip plus decompdecomp's own JDK (no FreeBSD JDK part) | the system's OpenJDK from pkg (`requires_java`); the zip has no FreeBSD decompiler, so build it with Ghidra's `buildNatives`, or use the ghidra port; add FreeBSD to `GHIDRA_OS` (`toolchains.py:253-256`) |
| m2c, decomp-permuter, luvdis, maspsx | Python | as they are (maspsx's `platforms`, :225-235, needs the FreeBSD host added) |
| IDO 5.3/7.1 (:596) | decompals' recompiled-C builds (Linux, macOS, Windows) | build from `ido-static-recomp`'s source for FreeBSD; check same output |
| KMC GCC 2.7.2 + binutils 2.6 (:36) | decompals' Linux and Intel-macOS builds | build from source (old GCC: may want lang/gcc rather than base clang); check same output |
| PS1 GCCs, binutils-mips (:874), gc-wii-binutils, agbcc (:963), ps3dev-gcc (:1003) | Linux/macOS builds | build from source |
| arm-gnu (:981) | Arm's prebuilt toolchains | pkg's arm-none-eabi GCC, if its version gives the same code, else build Arm's release from source |
| wibo (:783) and every pack that runs through it: CodeWarrior GC/Wii/DS/PS2/PSP, MSVC 6.0-2010, ee-gcc 2.95.x, pspsnc, sjiswrap | wibo on Linux and macOS (it runs x86 code itself, with each OS's own system calls) | wibo has no FreeBSD port: run these through wine instead (below), or port wibo, which is a project for wibo's own developers |
| wine packs (`wine = true`: Visual C++ 2015/2017, a user's own copy) | the user's wine (`wine.py`) | FreeBSD's wine from pkg; `wine.install_steps` (`wine.py:72-85`) needs a FreeBSD sentence |
| `runtime-i386` compilers: ee-gcc 2.96, 2.9-991111, 3.2 (:237), psp-gcc 1.3.1/1.7.1 | prebuilt 32-bit Linux programs | out of scope: they only run under the Linux compatibility layer |
| clang-5.0.2 (PS4, :1234) | prebuilt x86-64 Linux, `native_only` | out of scope as shipped; LLVM 5.0.2 from source is a long shot on a current FreeBSD |

## The big risk: 32-bit Windows programs under FreeBSD's wine

Most compilers decompdecomp runs are 32-bit Windows programs: MSVC 6.0-2010, CodeWarrior. Without wibo, FreeBSD
would have to run them with wine. FreeBSD 15 no longer builds 32-bit packages, and 32-bit wine on 15 is currently a
workaround: `pkg32.sh` fetching the 14.x i386 packages, with wine/wine64 version mismatches reported. Wine's newer
WoW64 mode (32-bit Windows programs in a 64-bit wine) is described as hit or miss on FreeBSD. Sources:
https://forums.freebsd.org/threads/freebsd-15-32-bit-wine-issues.102621/ and
https://lists.freebsd.org/archives/freebsd-pkg/2025-December/001772.html.

Check this first, on the user's FreeBSD 15 server:
- Can MSVC 6.0's `cl.exe` and a CodeWarrior `mwcceppc.exe` compile a file with pkg's wine (WoW64), and with a 14.x
  i386 wine?
- Does the output match byte for byte what wibo gives on Linux for the same input?
- How long is one compile, with the wine server kept running as `compile.py` already does
  (`consoles/pc/project_template/tools/compile.py:28-40`)?

If 32-bit wine isn't dependable on 15, FreeBSD gets only the consoles whose compilers build natively (N64, PS1,
GBA, PS3), plus Visual C++ 2015/2017's 64-bit-hosted compilers through wine64.

## What it would take

1. **Name the host `freebsd-x86_64`** in `current_platform`, without the release number, and give the docs and
   Setup a sentence for FreeBSD.
2. **Use the BSD `ps` code on FreeBSD**: the macOS branches of `agents._proc_start`, `agents._strays` and the memory
   watchdog (`CompilerMemoryWatchdog`). Check each `ps` option against FreeBSD's `ps`. Then builds and compiles get
   memory caps there too; FreeBSD's `rctl` could cap a whole build more tightly, but it needs `kern.racct.enable=1`
   at boot, so not as the default. Compiler limits: FreeBSD's `limits -v` could stand in for `prlimit`
   (`compiler.py:112`).
3. **`decomp serve` with no compilers:** the app starts, the TUI and browser GUI work, rooms and agents work, objdiff
   and Ghidra are set up as in the table. Make the test suite pass there (skipping what needs a missing tool, as brief
   26 does for ARM Linux), in a `vmactions/freebsd-vm` CI job or on the user's server.
4. **Windows packs through wine on FreeBSD:** a `runner` for wibo packs on hosts without wibo, using the wine route
   `wine = true` packs already have (prefix, kept wine server, `DECOMPNET_WINE`), only if the risk above checks out.
5. **Native compiler builds**, console by console (N64, PS1, GBA, PS3), each checked byte for byte against the Linux
   build on the demo games. Decide where the FreeBSD builds live (decompals' releases, or decompdecomp's own).
6. **Packaging:** `uv tool install` from a checkout, as the user does now, documented. A FreeBSD port later, if
   anyone wants it.

## What can't reasonably be supported (without the Linux compatibility layer)

- The prebuilt 32-bit Linux compilers (`runtime-i386`): PS2's ee-gcc 2.96, 2.9-991111 and 3.2, and PSP's GCC 1.3.1
  and 1.7.1.
- PS4's clang 5.0.2 as shipped.
- wibo itself, unless wibo's developers port it.
- Agent helpers that ship only Linux, macOS and Windows binaries. Check each one decompdecomp drives
  (`app/agents.py`): the ones installed with npm may run on FreeBSD's Node, native-binary ones may not.

## Suggested order

1. Steps 1-3: FreeBSD runs `decomp serve` with rooms, agents, objdiff and Ghidra, and the tests pass. Small, and
   it's the server use case.
2. Check the wine risk above on FreeBSD 15. That decides how much of the rest is worth doing.
3. Rust tools and Ghidra's decompiler built for FreeBSD.
4. Compilers: through wine if the check passed; native builds for N64/PS1/GBA/PS3.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my assumptions and convictions, and challe
nge or correct me whenever you believe I may be wrong.
