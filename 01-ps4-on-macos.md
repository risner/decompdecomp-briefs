# Feature 01: PS4 games on a Mac, and every build of the PS4's compiler from our own repository

Severity: feature, medium (the Mac app refuses PS4 projects). Read 00-README.md first for setup, tests and the deliverables. Line
numbers here are at `33510fe` (upstream/main on 2026-12-22). Tried on an Apple silicon Mac in a throwaway copy of the source.
Branch: `feat/ps4-on-macos`.

## Where things stand

PS4 projects build with Clang 5.0.2. The app has only its Linux build (`clang-5.0.2`, `toolchains.toml:1277`, `native_only`), and
`host_error` (`consoles/ps4/scratch.py`) refuses every computer but Linux x86-64. Everything else a project's build runs is
Python and ninja (`project_template/tools/`).

**No Linux VM is needed.** LLVM published the same release for the Mac:

- https://releases.llvm.org/5.0.2/clang+llvm-5.0.2-x86_64-apple-darwin.tar.xz (254,794,392 bytes)
- SHA-256 as downloaded 2026-12-23: `aa535704246f1cc55ec67b2b0579112c4bb1049c991a4bb0e1da7009bb1b832e`. There is a `.sig`
  beside it: check it.

It's an Intel program, so Apple silicon runs it through Rosetta 2, which ends with macOS 28 (study 11).

**A native ARM64 build works too,** from LLVM's own source of the same release. It needs neither Linux nor Rosetta, and was five times as
fast. Brief 04 builds it.

**All three builds come from our repository** (the user's decision, 2026-12-25), so that none is lost if LLVM removes its files. The release of
`decompteam/clang-5.0.2` has brief 04's ARM64 build, and unmodified copies of LLVM's Linux and Intel Mac builds. Linux moves
over in this PR too: today it downloads from releases.llvm.org.

## What was tried

- That build and the Linux one gave identical objects for every C file of musl 1.2.5 that compiles (1,483), with the project's
  own flags (`compiler_flags.py`). Brief 04 repeated it with 1,343 C++ files, one `-flto` file and a linked program: the Linux, Intel Mac
  and ARM64 builds all gave the same bytes (2026-12-25).
- The ARM64 build gave the same 1,483 objects, and the same object as the Intel Mac build for one small C++ file (classes, a template, a
  lambda). All 1,483 took 5.8 s, against 29.3 s for the Intel build under Rosetta. The PS4 tests pass with it (69 passed, 4
  skipped).
- With a Mac part in `toolchains.toml` and `host_error` letting macOS through, the PS4 tests gave 69 passed and 4 skipped on the
  Mac. The 4 that failed are the cases of
  `test_unsupported_hosts_are_told_to_use_the_linux_app_before_resolving_a_compiler`: the prototype asked for the real
  computer, not the test's.
- The Linux build runs in a Linux VM on the Mac too (Colima with Rosetta): 73 passed, 4 skipped. That's the way back if the Mac
  build has a problem. Docker Desktop 4.17 used QEMU, which was far slower.

## When

**After brief 04's release is published.** Take each file's address and SHA-256 from the release (the last command of brief 04's `do.sh` prints
them), not from a local build. If the release isn't there, stop and ask the user.

## What the PR does

1. The parts for `clang-5.0.2`, all three from that release and none from releases.llvm.org:
   - `linux-x86_64`: LLVM's Linux build. Only the address changes. The SHA-256 has to stay
     `15a97aa654b529793da7d115bcfdd8b93281d94f86ec98f0850aff7cf82cbb3f`: it's the same file.
   - `macos-x86_64`: LLVM's Intel Mac build. Its SHA-256 has to be the one above.
   - `macos-arm64`: brief 04's build.

   A new address makes `changed()` (`toolchains.py`) take every Linux install made before for an old one, though the file is the same. Look at
   what those users then see, and whether they download 259 MB again for nothing. Tell the user before choosing what to do about it.
2. `host_error` accepts a computer the compiler has a build for, instead of naming Linux. Windows still gets its message. Check
   the other places that say "Linux x86-64 app": the console's `packs`, the compiler's description, `README.md:129`,
   `ROADMAP.md` and the tests' skips.
3. `native_only` stays, so nothing sends this compiler to a VM.
4. The compiler's `source` line in `toolchains.toml` names where the three builds come from.

PS4 imports analyse with Ghidra: check one on the Mac, from the default toolchains folder, which has a space in its path (brief 98).

## Tests

- The case above changes: both Macs are accepted, Windows and ARM Linux are still refused.
- The PS4 tests run on a Mac instead of skipping: `tests/test_ps4_*.py`, and `tests/test_consoles.py` and
  `tests/test_compile_tools_integration.py` for the PS4.
- Objects from the two builds are identical on some C++ too, with the project's own flags. If one differs, stop and say so: the
  Linux build in the VM is then the way.

- **A test to fix on the way** (found with brief 89; tests only): `test_a_machine_draft` in `tests/test_consoles.py`, which this PR runs for the
  PS4, fails for the DS where m2c is installed and Ghidra isn't. Its skip takes "the console has an m2c target" for "m2c can draft it". m2c
  reads assembly files, and a DS project has none (`ROADMAP.md`, "Drafts in project mode"), so only Ghidra drafts it. Skip it there, saying it needs
  Ghidra. Reproduce: `DECOMPNET_TOOLCHAINS` set to a folder with links to the installed toolchains, all but `ghidra`, then
  `uv run pytest -q tests/test_consoles.py -k "nds and draft"`.

## Not in this PR

- Windows. LLVM may have a Windows build of 5.0.2 too. If it does, say so.

## Links

The user's, about running Intel programs on Apple silicon:

- https://stackoverflow.com/questions/75912343/how-to-use-dockers-rosetta-2-x86-64-emulation-when-building-a-docker-image-on-a
- https://developer.apple.com/documentation/virtualization/running-intel-binaries-in-linux-vms
- https://github.com/irina-exe/ARM-x86-Compatibility-Research (Rosetta 2 ends with macOS 28: study 11)

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
