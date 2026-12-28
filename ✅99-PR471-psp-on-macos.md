# Feature 99: PSP games on a Mac

Severity: feature, medium (no PSP compiler can be installed on a Mac today). Read 00-README.md first for setup, tests and the
deliverables. Line numbers here are at `33510fe` (upstream/main on 2026-12-22). Tried on an Apple silicon Mac in a throwaway
copy of the source. Branch: `feat/psp-on-macos`.

**Done: PR #471, merged on 2026-12-28** (not in a release yet).

## Where things stand

All 14 PSP compilers list only `linux-x86_64` in `src/decompnet/toolchains.toml` (:360-595), so Setup can't offer them on a Mac.
That is history, not a limit: the PSP came with #105 (2026-10-25), for Linux only, and #197 (2026-11-04) then made the PS2's compilers
run on Macs and left the PSP's as they were. They are two kinds, and the app can already run both kinds on a Mac, for the PS2:

| Compilers | What they are | On a Mac |
|---|---|---|
| CodeWarrior for PSP (11 builds), SN's `pspsnc` | Windows programs, run through wibo | wibo has a Mac build: no Linux needed |
| `psp-gcc-1.3.1`, `psp-gcc-1.7.1` | 32-bit Linux programs, need `runtime-i386` | the optional Linux runner (`linuxvm.py`, `docs/linux-compiler-vm.md`) |

## What was tried

- **CodeWarrior 3.0.1 (121) and `pspsnc`** compile a function with the Mac's wibo, also from a folder with a space in its path
  (brief 98's bug isn't theirs). Only `platforms` stops them.
- **Both GCCs** with `linux_vm = true`, as `ee-gcc-3.2` has: they install, and compile.
- With both changes, the PSP tests gave 57 passed, 5 failed and 5 errors. Every failure is `projects/demo-psp/build.py` at its
  link step, which runs `psp-ld` through `run_in`: `No such file or directory: '.../linux-vm/psp-gcc-1.3.1/bin/psp-ld'`.
  The compiles before it work. `run_in` seems not to turn the linker's path into the one inside the VM: the build gives
  the program's path itself instead of the toolchain's own command. Check.

## What the PR does

1. `platforms` for the 12 Windows compilers: add `macos-x86_64` and `macos-arm64`, as `mwcps2-3.0.1` has.
2. `linux_vm = true` for the two GCCs, and their linker and assembler run in the VM too. `psp-gcc-1.7.1` uses 1.3.1's assembler
   (`{tc:psp-gcc-1.3.1}` in its `cc`): check that both folders are there in the VM.
3. Setup and its page say what they say for the PS2's compilers. `docs/linux-compiler-vm.md`, `README.md` and `ROADMAP.md` name
   the PSP too. `AGENTS.md`, "Check every feature on the console you touch", says what to run before a column is ticked.

If step 2 turns out large, make step 1 a PR of its own: 12 of the 14 compilers, and it changes only `toolchains.toml`. But the
demo needs `psp-gcc-1.3.1`, so the demo's tests come with step 2.

## Tests

- `tests/test_toolchains.py`: on `macos-arm64` each PSP compiler is supported, and which ones go through the VM.
- `tests/test_linuxvm.py`: a link through `run_in` names the linker by its path inside the VM (no VM needed).
- On the Mac: `tests/test_psp.py`, and `tests/test_consoles.py` and `tests/test_structs.py` with `-k psp`.
- The same source compiled on Linux and on the Mac gives the same object, for one compiler of each kind.

CodeWarrior and `pspsnc` are proprietary: ask the user before installing them.

## Links

The user's, about running Intel programs on Apple silicon. The runner already does this with Colima and Rosetta:

- https://stackoverflow.com/questions/75912343/how-to-use-dockers-rosetta-2-x86-64-emulation-when-building-a-docker-image-on-a
- https://developer.apple.com/documentation/virtualization/running-intel-binaries-in-linux-vms
- https://github.com/irina-exe/ARM-x86-Compatibility-Research (Rosetta 2 ends with macOS 28, and wibo's
  Mac build needs it: study 11)

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
