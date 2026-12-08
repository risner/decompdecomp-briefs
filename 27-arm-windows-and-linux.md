# Study 27: decompdecomp on ARM Windows and ARM Linux

Severity: feature study (not a bug). Read 00-README.md first for setup. Line numbers are at `906cf90` (main on
2026-12-04). Deliverable: not a diff yet. A short write-up of what was checked on real ARM machines, which of the
steps below are worth doing, and one brief per PR-sized step. Nothing here has been run on ARM Windows; ARM Linux
was seen only as far as brief 26 (Ubuntu 22.04, aarch64: the app's own Python code and tests run, the compilers
don't).

## Scope

- **In:** tools built for ARM, and the translation the operating system itself provides, the way decompdecomp
  already uses Rosetta 2 on Apple Silicon (`rosetta = true` parts in `toolchains.toml`, e.g. wibo :783-800, KMC GCC
  :36-62; `toolchains.unsupported_cpu`, `toolchains.py:128-136`; the Mac's Linux runner starts Colima with
  `--vz-rosetta`, `linuxvm.py:110-111`). On Windows 11 on ARM that is Windows' own x64/x86 emulation.
- **Out:** add-on emulators the user would have to install and decompdecomp would have to drive: FEX
  (https://github.com/FEX-Emu/FEX), box64/box86, qemu-user through binfmt_misc, and Wine builds that lean on them
  (Wine's ARM64EC mode with FEX for x86 code). Also out: running an x86-64 Linux distribution in a VM on an ARM
  Linux host.

## Where things stand

- `toolchains.current_platform` (`toolchains.py:119-125`) names the host `<os>-<machine>`: `linux-aarch64`,
  `windows-aarch64`, `macos-arm64`. `unsupported_cpu` (:128-136) accepts only x86-64 hosts and `macos-arm64`, and
  refuses every other host for the whole app: the CLI at start (`app/cli.py:394`), Setup (`toolchains.py:611`), and
  the GUI's reason a compiler can't be installed (`app/engine/gui.py:103`).
- A toolchain's downloads (`parts`) list the hosts they run on (`platforms`); a part with no list runs anywhere
  (`Toolchain.parts_for`, `toolchains.py:96-99`). Only these list an ARM Linux or ARM Windows host:
  - `linux-aarch64`: objdiff-cli (:717), dtk (:750), ghidra (:823), jdk (:846), cloudflared.
  - `windows-aarch64`: ghidra only. Its native folder is mapped to the Intel one, run emulated, as Ghidra's own
    docs say (`GHIDRA_OS`, `toolchains.py:253-256`). That is the one place ARM Windows is already planned for.
- On Windows, a toolchain with only a Linux build runs inside WSL 2 (`Toolchain.via_wsl`, `toolchains.py:101-103`;
  `wsl.wanted`, `wsl.py:51-53`). `LINUX` is `linux-x86_64` (:40) and `WSL_PLATFORM` `wsl-x86_64` (:42): every such
  build is an x86-64 Linux program.
- Releases are x86-64 only:
  - Linux: `packaging/linux/build.sh` builds the .deb (`Architecture: amd64`, :57), the .rpm (`BuildArch: x86_64`,
    :85) and the AppImage (`appimagetool-x86_64`, :15).
  - Windows: `packaging/windows/build.ps1` bundles an x86-64 CPython (:31), compiles the launcher with
    `/platform:x64` (:87) and builds x64 MSI and setup files (:131-132, :176, :189).
- CI (`.github/workflows/check.yml`): Windows x64, macOS (the self-hosted Apple Silicon runner and Intel), Ubuntu
  24.04 x64. GitHub now has free ARM runners for public repositories: `ubuntu-24.04-arm` and `windows-11-arm`
  (https://github.blog/changelog/2025-08-07-arm64-hosted-runners-for-public-repositories-are-now-generally-available/).
- Python packages (`uv.lock`):
  - Linux aarch64: every package with native code has a wheel except pygfxd, which built from its sdist without
    trouble on Ubuntu 22.04 aarch64.
  - Windows ARM64: capstone 5.0.9 has no win_arm64 wheel (cryptography 50.0.2, pulled in by a dependency, neither),
    so a native ARM64 Python would build capstone from source (CMake and the MSVC ARM64 tools). pythonnet and
    clr-loader (the Windows window) are pure Python on .NET Framework 4.8.1, which Windows on ARM has natively.

## What each host would run

How decompdecomp runs each console's compilers today, and what that means on ARM:

| How it runs today | Examples | ARM Windows (Windows' emulation) | ARM Linux (native only) |
|---|---|---|---|
| Windows .exe, run directly on Windows, through wibo on Linux and macOS | MSVC 6.0-2010 packs (:1029, :1064), CodeWarrior GC/Wii (:902), DS (:913), PS2 and PSP CodeWarrior, ee-gcc 2.95.x, pspsnc, sjiswrap | yes, as on x64 Windows (32-bit x86 programs run emulated) | no: wibo runs x86 code natively, so it needs an x86 CPU |
| Windows .exe through wine on Linux and macOS (`wine = true`, `wine.py:1-12`) | Visual C++ 2015/2017 (:1147), a user's own 2015-or-newer copy | yes, run directly | no: wine on ARM Linux runs ARM Windows programs, x86 ones only with FEX or box64 (out of scope) |
| x86-64 Linux build | IDO (:596), KMC GCC (:36), PS1 GCCs, agbcc (:963), ps3dev-gcc (:1003), binutils-mips (:874) | IDO, binutils-mips, gc-wii-binutils, arm-gnu and dsd have Windows builds and run emulated; the rest go through WSL today, and WSL on ARM runs ARM64 Linux: no | only with a native aarch64 build (see below) |
| 32-bit x86 Linux build with its own runtime (`runtime-i386`, :17) | ee-gcc 2.96, 2.9-991111, 3.2 (:237), psp-gcc 1.3.1, 1.7.1 | no (WSL) | no: closed prebuilt i386 programs |
| prebuilt x86-64 Linux, `native_only` | clang-5.0.2 for PS4 (:1234) | no | only from source (LLVM 5.0.2: old, heavy) |
| Rust tools with ARM releases | objdiff-cli, dtk | Windows x64 build, emulated (or an ARM64 build if upstream adds one) | yes, today |
| Java and Python | Ghidra + JDK, m2c, decomp-permuter, luvdis, maspsx | yes | yes (maspsx's `platforms` list, :225-235, just needs `linux-aarch64` added) |

So, by console:
- **ARM Windows** (x64 build under Windows' emulation): PC, Xbox, GameCube/Wii, DS, N64 (IDO's Windows build) as
  on x64 Windows. Not: the toolchains that only reach Windows through WSL (PS1 GCCs, PS2 ee-gcc 2.9x/3.2, PSP GCC,
  GBA's agbcc, PS3's ps3dev-gcc, KMC GCC for N64, PS4).
- **ARM Linux**: GBA (agbcc from source plus Arm's aarch64-hosted arm-none-eabi), N64 (with ARM builds of IDO and
  KMC GCC), PS1 (with ARM builds of the old GCCs), PS3 (ps3dev-gcc from source). Not: PC, Xbox, GameCube/Wii, DS,
  PSP, and the PS2 compilers (all run x86 code through wibo or wine, or are prebuilt i386 programs). PS4 only with an
  LLVM 5 built from source.

## Windows on ARM: what it would take

Two ways to do it:
- **A. The x64 app under Windows' emulation.** The current x64 installer, its bundled CPython and every Windows tool
  run emulated. This is the least work and covers everything x64 Windows runs today except WSL.
- **B. A native ARM64 app**, with the x86/x64 tools still emulated. Faster UI and Python, but it needs capstone built
  for ARM64, a second Windows release, and an ARM64 CPython bundled. Only worth it after A works and someone finds
  A too slow.

For A:
1. **Tell an emulated process it's on ARM.** An x64 Python running emulated may well report `AMD64` from
   `platform.machine()`; check on a real machine (`windows-11-arm` runner). If it does, `current_platform` says
   `windows-x86_64` and the app offers WSL for Linux-only toolchains, which then fail with an exec-format error
   inside an ARM64 WSL. Ask Windows for the real machine (`IsWow64Process2` via ctypes, or
   `PROCESSOR_ARCHITEW6432`/registry) and report `windows-aarch64`.
2. **Let `windows-aarch64` take Windows x64 parts**, the way GHIDRA_OS already maps it: `parts_for` falls back to
   `windows-x86_64` parts on `windows-aarch64`, and `unsupported_cpu` accepts `windows-aarch64` (say in Setup that
   these tools run emulated).
3. **No WSL for x86-64 Linux toolchains on ARM:** `via_wsl` is false on `windows-aarch64`, so Setup says the
   compiler isn't available on ARM Windows instead of failing later.
4. **Installer:** check the x64 MSI and setup.exe install and start on Windows 11 on ARM; the WiX `-arch x64` build
   should install as an x64 app.
5. **CI:** a `windows-11-arm` job running the existing Windows test set (with the x64 Python, to match what ships).
6. **Measure** compile and Ghidra times against x64 Windows, so the docs can say what to expect.
7. **Worth a separate look, x64 Windows too:** the wibo packs that have only Linux and macOS parts (ee-gcc-2.95.x,
   mwcps2, pspsnc, mwccpsp; `toolchains.toml` :274-595) are Windows programs. Windows runs them through WSL plus
   wibo today. If they got a part for Windows that runs the .exe directly, both x64 and ARM Windows would run them
   without WSL.

## Linux on ARM: what it would take

1. **Stop refusing the whole app** (`unsupported_cpu`, `toolchains.py:128-136`). Let ARM Linux start and decide
   per toolchain: `Toolchain.supported` already says no for one with no part for this host, and Setup shows why.
   The refusal text becomes a per-tool note: "this compiler runs x86 code; decompdecomp can't run it on an ARM
   computer". `decomp serve`, the TUI, rooms, objdiff, Ghidra and the Python tools work as they are.
2. **ARM builds of the compilers that have source.** decompals' releases have no `linux-aarch64` builds of these, so
   each needs an upstream release or a build decompdecomp hosts, with the sha256 pinned like the others:
   - IDO 5.3 and 7.1 (`ido-static-recomp`: recompiled C, should build anywhere);
   - KMC GCC 2.7.2 and binutils 2.6. Even the macOS ARM part is an Intel build under Rosetta (:57-62), so an ARM
     build of this old GCC has never been made; check that it builds and still produces byte-identical output;
   - the PS1 GCCs (decompals' old-gcc builds) and maspsx;
   - binutils-mips and gc-wii-binutils (binutils builds on aarch64);
   - arm-gnu: Arm publishes an AArch64-Linux-hosted arm-none-eabi toolchain; add a part (the other hosts' parts are
     at :981-1001);
   - agbcc, ps3dev-gcc (source);
   - dsd (Rust; build or ask upstream for an aarch64 release).
   Each new build has to be checked against an existing x86-64 build: same object bytes for the same input, the way
   the demo games' tests check matching today.
3. **Packaging:** aarch64 .deb, .rpm and AppImage (`build.sh` hard-codes amd64/x86_64 at :15, :57, :85).
4. **CI:** an `ubuntu-24.04-arm` job; brief 26's skips keep the demo tests honest there.
5. **Docs:** a host table saying which consoles work on which host.

## What can't reasonably be supported

- On ARM Linux: anything that runs x86 code. That's wibo (every CodeWarrior pack, MSVC 6.0-2010, ee-gcc 2.95.x,
  pspsnc, sjiswrap), wine (Visual C++ 2015/2017, a user's own copies), and the prebuilt i386 compilers
  (`runtime-i386`: ee-gcc 2.96/2.9/3.2, psp-gcc). So PC, Xbox, GameCube/Wii, DS, PSP and PS2 stay x86-only on
  Linux. They'd need FEX/box64 or qemu-user, which is out of scope.
- On ARM Windows: the x86-64 Linux toolchains that reach Windows only through WSL, since WSL on ARM runs ARM64
  Linux. Same reason as above.
- PS4's clang 5.0.2 on ARM Linux, unless someone builds LLVM 5.0.2 for aarch64 and keeps it working. Probably not
  worth it.

## Suggested order

1. Windows on ARM, the x64 app under emulation (steps 1-5 above): small, and covers the most consoles.
2. ARM Linux: lift the app-wide refusal so it runs with per-toolchain answers (objdiff, Ghidra, `decomp serve`,
   rooms), plus the ARM CI job.
3. ARM Linux, console by console: GBA first (agbcc from source plus Arm's toolchain), then N64 (IDO, KMC GCC), PS1,
   PS3. Each its own PR, each with byte-for-byte checks against the x86-64 build.
4. Native ARM64 Windows app (way B), only if someone asks for it.

## Questions to answer on real machines first

- What `platform.machine()` and `sys.getwindowsversion()` report in the bundled x64 CPython on Windows 11 on ARM.
- Whether the x64 MSI installs and the app's window (WebView2 through pythonnet, `winwindow.py`) works emulated.
- How much slower an emulated MSVC 6.0 and CodeWarrior compile is (agents compile thousands of times).
- Whether KMC GCC 2.7.2 builds for aarch64 and gives the same objects.

## Brief 25/26 report

On a linux-aarch64 host, 24 of the 67 toolchains still count as supported, including the CodeWarrior and MSVC packs, because their parts name no hosts. Its plan that "Toolchain.supported already says no" for x86-only tools on ARM Linux doesn't hold as it stands.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
