# Fix 71: pret's `agbcc_arm` (gcc_arm) is configured for the 64-bit computer it's built on, Macs included

Severity: low (nothing in decompdecomp selects `agbcc_arm` yet). Read 00-README.md first, but **this brief's
repository is pret/agbcc, not decompdecomp**: the README's clone, `uv sync`, ruff and pytest steps don't apply, and
this brief gives its own commands (as brief 66 does). Its deliverables and who-runs-what rules do apply. Line numbers
here are at pret/agbcc `da598c1` (master on 2026-01-20). **Do after brief 69**, and read what 69 found first. The
research behind this brief was shallow: expect errors, and correct them. Branch: `gcc-arm-64-bit-host` (pret has no
branch-name rule).

## Why

Brief 69 left this out on purpose: its fix is the smallest one for `agbcc_arm`'s garbage `double` constants, and
"real 64-bit Darwin host support" is a separate PR (69, "What the PR does" and its Mac bullet). Brief 67 (#397)
dropped decompdecomp's own attempt at it from its first version: hand-made `xm-aarch64.h`/`xm-x86_64.h`,
`configure` changed by string replacement, and `config.guess`/`config.sub` fetched unpinned (67, item 3). If
decompdecomp ever offers `agbcc_arm` on a Mac, it should build pret's source as it is, which needs this in pret.

Today `gcc_arm` is only ever told it's on a 32-bit i386 Linux host, whatever it's built on:

- `build.sh:21-23`: `cd gcc_arm && ./configure --target=arm-elf --host=i386-linux-gnu && make cc1`, on Linux, on a
  Mac (pret's CI `build-macos` job runs the same script), on arm64 and x86_64 alike.
- `gcc_arm/config/` has one host: `i386/xm-i386.h`, with `HOST_BITS_PER_LONG 32` (:33). Pointers and `long` are 64
  bits on every machine it's actually built on, so code that stores one in the other's place breaks; brief 69's
  `double` constants are one case.
- `gcc_arm/configure.in` picks the host file from the host's cpu (`host_xm_file`, :724-745 and :817-858);
  `gcc_arm/config.guess` hands over to the top-level one, and `gcc_arm/config.sub` is from 1998 (:3): neither knows
  `aarch64`/`arm64` or a modern `*-apple-darwin*`, so `--host` can't name a Mac today.

RetroReversing's fork builds `agbcc_arm` on a Mac with `--host=i386-linux-gnu` kept, plus source edits that move a
`CONST_DOUBLE`'s words out of the pointer-sized slot (its `src/decompnet/toolchains.py:1704-1715`,
`_AGBCC_ARM_EDITS`, and `_build_agbcc` :1725). Read it: it's evidence of what breaks. If any of its code is taken,
`COMMIT.txt` gets its author's `Co-authored-by:` line (00-README.md, "Attribution"); find the author with
`git log -S` on that block.

## The catch: `HOST_WIDE_INT`

`gcc_arm/machmode.h:30-36` makes `HOST_WIDE_INT` a `long` when `HOST_BITS_PER_LONG > HOST_BITS_PER_INT`. A real
64-bit host file would turn every `HOST_WIDE_INT` from 32 to 64 bits: constant folding, `INTVAL`, overflow checks
(brief 68's `cse.c` lines are this kind) and so the code `agbcc_arm` writes could change. Decomps need byte-identical
output. So the host file says what the host really is (64-bit `long` and pointers) **and** keeps
`HOST_BITS_PER_WIDE_INT` at 32, unless a comparison proves 64 changes nothing (unlikely; don't chase it).

## What the PR does

1. **A 64-bit host file** in `gcc_arm/config/` (for example `xm-lp64.h`, or one per cpu if `configure.in` needs
   that): the sizes of x86_64 and arm64 on Linux and macOS, `HOST_BITS_PER_WIDE_INT 32`, and the same other settings
   as `xm-i386.h`. With a comment saying why `HOST_WIDE_INT` stays 32 bits.
2. **`configure.in` and `configure`** pick it for `x86_64-*-linux*`, `aarch64-*-linux*`, `x86_64-*-darwin*` and
   `aarch64-*-darwin*`/`arm64-*-darwin*`. Check whether pret regenerates `configure` (autoconf 2.13) or edits it by
   hand, and do the same; say which in `PR.md`.
3. **`config.guess` and `config.sub`** that know those hosts: newer copies committed to the repository, with their
   upstream date in `PR.md`, never downloaded at build time.
4. **`build.sh`** stops forcing `--host=i386-linux-gnu`: no `--host` (configure guesses), or the guess passed
   explicitly. A 32-bit build host, if anyone has one, still gets `xm-i386.h`.
5. Nothing in `gcc/` (agbcc, old_agbcc): they don't use this configure.

## Checks (in place of tests: pret has none)

1. **Same output.** Build `agbcc_arm` both ways (today's `build.sh`, and this branch) on Linux x86_64, and compile
   the same corpus with each: every `.c` under `libc/` and `libgcc/` (as brief 68's 250-file run did), plus brief
   69's files (`dtoa.c`, `ecvtbuf.c`, `mprec.c`), at `-O2` and `-O0`. Every `.s` identical, except brief 69's
   constants, which must now be right and the same on every run (run each three times).
2. **A Mac.** The user's Apple silicon Mac and their Intel Mac (00-README.md's machines): `build.sh` runs without
   edits, and the corpus gives the same `.s` as Linux. Log each run with `script`.
3. **pret's CI**: `build-linux` and `build-macos` pass on the user's fork (risner/agbcc) before the PR opens.
4. ASan/UBSan (`-fsanitize=address,undefined`) on the Linux build: the corpus runs with no new reports.

## Deliverables

00-README.md's, for pret/agbcc: `do.sh` (csh), the diff, `COMMIT.txt`, `PR.md` in pret's voice (short, what changes
for people building agbcc), and the logs. The PR is from `risner:gcc-arm-64-bit-host` into `pret:master`; the user
opens it.

## After this PR

decompdecomp can then build `agbcc_arm` on a Mac from pret's pinned source with no edits (brief 69's last section);
that's a later decompdecomp brief, once something selects `agbcc_arm`.
