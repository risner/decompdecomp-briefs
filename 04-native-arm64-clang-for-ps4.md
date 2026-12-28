# Build 04: a native ARM64 Clang 5.0.2 for Macs, built once in a `decompteam` repository

Severity: feature, medium (PS4 on Apple silicon without Rosetta 2, which ends with macOS 28: study 11). Read 00-README.md first. Its
commands are for the decompdecomp repository. This brief makes **a new repository**, so what to deliver is below. Brief 01 (PS4 on
macOS) uses what it publishes.

**Status (2026-12-28):** the repository is `decompteam/clang-5.0.2`, with LLVM's history and our change on top, not the small one suggested below. Its workflow passed on 2026-12-25 on GitHub's own Macs.
It has no release yet: the tag `5.0.2-1` hasn't been pushed (part 5 of `do.sh`). Our own runners aren't needed for that, and the workflow
needs no change: each tag makes a release of its own, and a published file is never replaced. The app still downloads Clang from releases.llvm.org until brief 01.

## What it is

LLVM published Clang 5.0.2 for Intel Macs only. Its source is public (NCSA licence, `LICENSE.TXT`, which allows giving out builds as long as
that text goes with them). It builds as an ARM64 program with one change: `lib/Support/regex_impl.h` uses the include guard
`_REGEX_H_`, as the Mac's own header does.

Users download the result, so nobody has to build it. A build takes about 40 minutes of processor time: 4 minutes on an 18-core Mac, far
longer on a small one.

## A small repository, not a fork of LLVM

It holds the build script, the workflow, the licence and a README. LLVM's source is fetched from releases.llvm.org by its SHA-256.
A fork of LLVM would bring its whole history for a one-line change. decompals does it this way for the old GCCs
(https://github.com/decompals/old-gcc).

Suggested name: `decompteam/clang-5.0.2-macos-arm64`. Ask the user. If other native builds are to follow (KMC GCC for N64, study 11),
a general name such as `decompteam/macos-arm64-compilers` saves a second repository.

## What was tried

`repro/build-clang-5.0.2-arm64.sh` does all of it, and ran from nothing on 2026-12-23 (macOS 26, 18 cores): checks the three
archives, makes the change, builds with CMake 3.27.9 (CMake 4 refuses this source), strips, signs ad hoc and packs. The result:

- `clang-5.0.2-macos-arm64.tar.xz`, 15 MB (LLVM's Intel one is 255 MB). It holds `bin/clang`, `bin/ld.lld` (the PS4 demo links with it),
  `lib/clang/5.0.2/include` and `LICENSE.TXT`. It needs only the Mac's own libraries, and says macOS 12 or later. It was run only on
  macOS 26.
- For the 1,483 C files of musl 1.2.5 that compile, with the PS4 project's own flags: the same bytes as LLVM's Linux build. In 6 s, against 29 s
  for LLVM's Intel Mac build under Rosetta.
- One small C++ file: the same bytes as the Intel Mac build.
- decompdecomp's PS4 tests, in a copy that lets macOS through: 69 passed, 4 skipped.

## What to deliver

In the work directory, a folder `repository/` with:

1. The build script above, reviewed. Its `sed` as a patch file is clearer to a reader.
2. A GitHub Actions workflow on an Apple silicon runner (`macos-14` or newer; free for public repositories). It builds, runs the check
   below, and on a tag attaches the archive and its SHA-256 to a release. Actions pinned by commit, and permissions as small as they can be.
3. The check: compile a set of C and C++ files with this build and with LLVM's own Linux build, with `compiler_flags.py`'s flags, and compare the
   objects with `diff -rq`. The Linux half runs in an Ubuntu 22.04 job, which needs `libtinfo5`. One different object fails the release.
4. `README.md`: what it is, the one change, how to build it, and that it isn't LLVM's own release. `LICENSE.TXT` too.
5. `do.sh`: the user's commands: create the repository, push, tag. **The user runs them all.** Creating a repository in `decompteam` needs
   the right to: ask whether the user has it.

Then give the release's address and SHA-256 to brief 01.

## To find out

- Does the archive run on macOS 12 to 15? The runners have some of these.
- Does a file downloaded by the app get macOS's quarantine mark? An ad hoc signature is enough without it. Check with the app's own
  download.
- Are two builds the same file? If not, pin the release's file and don't ever replace it.
- C++: compare many files, not one.

## Not in this brief

- decompdecomp itself: brief 01.
- Intel Macs: LLVM's own build does.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
