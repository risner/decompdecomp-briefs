# Fix 69: agbcc_arm writes double and float constants wrong on 64-bit computers

Severity: medium. Read 00-README.md first, but **this brief's repository is pret/agbcc, not decompdecomp**, like briefs
66 and 68: the README's clone, `uv sync`, ruff and pytest steps don't apply, and this brief gives its own commands. Its
deliverables and who-runs-what rules do apply. Line numbers here are at pret/agbcc `da598c1` (master on 2026-01-20,
still the newest commit on 2026-12-14). Branch: `arm-double-constants` (pret has no branch-name rule).

**Status (2026-12-14): pret/agbcc PR #96 open** (https://github.com/pret/agbcc/pull/96, from
`risner:arm-double-constants`, one commit). Tested on Linux and on the user's Mac (arm64): every file the same on
every run, and the Mac's output byte-identical to Linux's. The work directory (still
`~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run`) has the diff, `do.sh`, `check.sh`, `COMMIT.txt`,
`PR.md`, the corpus, `small.log` and `full.log`. Next: pret's review; when it merges, brief 70.

**Status (2026-12-15): may never merge.** pret/agbcc isn't taking new PRs (2026-12-15), so this may never merge. Making `agbcc_arm` selectable in decompdecomp then means
decompdecomp builds it with this fix applied itself, as #397 applies brief 68's (`_AGBCC_CSE_EDITS`), not waiting for
pret.

**Round 2 (2026-12-15).** pret's feedback on Discord: AI use is fine if disclosed, but the PR text and a code
comment were far too long ("communicate as a person"). So the code now copies `c9378dc`'s added lines unchanged
(checked line for line; same output as round 1 on all 232 files), the `real.h` comment change is gone, and
`COMMIT.txt` and `PR.md` are a few plain sentences that name `c9378dc`'s lines (`gcc/real.h:354-360`,
`gcc/emit-rtl.c:3341-3342`, `gcc/varasm.c:1836-1844`, `:1858-1859`, `:2976-2977`, `:3401-3402`) and end with an
AI disclosure. Round 1's files are kept as `*-v1.*`; `69-v1-to-v2.diff` takes commit `62106bc` to round 2, and the
round-2 lines at the end of `do.sh` amend the commit and update the PR body. The `pr96-*` files in the work
directory are drafts from another session; their disclosure names DeepSeek 4.1, which the user should check
against what was actually used. A first attempt (a
change to `real.c`'s `endian` that did nothing) is kept in `first-attempt/`; see "The first attempt" below.

## Why

`agbcc_arm` (pret's ARM-mode compiler, `gcc_arm/`) writes the **high** word of most `double` constants, and some
`float` constants, as 0 or as the top of a heap address. When it's an address the output changes from run to run;
when it's 0 it's the same every run and still wrong. Brief 66's round 3 found it on Macs; it happens with pret's own
released `agbcc_arm` (`agbcc.tar.gz`, sha256 `bcf0197e…`) and with one built as `build.sh:21-22` does
(`./configure --target=arm-elf --host=i386-linux-gnu && make cc1`).

ARM's FPA format prints the high word first. From `dtoa.c`, whose `0.301029995663981` (log10 2) should be
`0x3fd34413, 0x509f79fb`:

```text
	.long 0x55de, 0x509f79fb	@ double 4.66463797643861809715e-310
	.long 0x5563, 0x509f79fb	@ double 4.63853742820974524768e-310
```

The changing first word is the high word (the earlier version of this brief said "low word"; that was wrong). In
`strtod.c`, `2.0` and `4294967296.0` come out as `.long 0x0, 0x0` every run, and in `sf_frexp.c` `33554432.0f` as
`.word 0x0`. Over all of libc (232 files, run on Linux on 2026-12-14): `dtoa.c`, `ecvtbuf.c` and `mprec.c` changed on
every one of 5 runs, and 10 files had wrong constants (30 doubles, 5 floats).

Nothing in decompdecomp can select `agbcc_arm` today. Brief 67 dropped decompdecomp's Mac build of it until this is
fixed (next section).

## The cause

- `gcc_arm` is configured for a 32-bit i386 host (`config/i386/xm-i386.h:33`, `HOST_BITS_PER_LONG 32`), so
  `HOST_WIDE_INT` is a 4-byte `int` (`machmode.h:30-36`). ARM keeps `LONG_DOUBLE_TYPE_SIZE` at 64 (`real.h:67-68`), so
  `REAL_VALUE_TYPE` is an 8-byte `double`: two `HOST_WIDE_INT`s.
- A `CONST_DOUBLE`'s elements are `rtunion`s (`rtl.h:83-94`), which also hold pointers: 8 bytes on a 64-bit computer.
- `immed_real_const_1` (`varasm.c:2066`) stores the two ints one per element, through `immed_double_const`
  (`:2091-2092`).
- The readers copy `sizeof u` bytes from `&CONST_DOUBLE_LOW` as if the ints were one array (`real.h:444-450` says to):
  `REAL_VALUE_FROM_CONST_DOUBLE` (`real.h:468-471`), `varasm.c:3243` (`decode_rtx_const`), `varasm.c:3668`
  (`output_constant_pool`), `config/arm/arm.c:4497` (`output_move_double`), `config/arm/arm.md:6448` and `:6470`.
  They get the low word right and the first element's 4 padding bytes as the high word: zero, or the top half of a
  pointer left in that memory.
- `init_emit_once` (`emit-rtl.c:3538`) stores 0.0, 1.0 and 2.0 contiguously, which is why `1.0` comes out right.
- Constants with wrong high words can compare equal, so CSE and the constant pool reuse one for another: that's why
  some instructions change once it's fixed (`dtoa.c`, `s_scalbn.c`, `sf_scalbn.c`).

**pret fixed this in `gcc/` in 2017**: `c9378dc` ("fix more 64-bit float bugs") copies one element at a time
(`gcc/real.h:354-360`, `gcc/emit-rtl.c`, `gcc/varasm.c`). `gcc_arm/` was added later (`cdc6e2c`, 2020-01-29) without
it. So agbcc and old_agbcc don't have this bug (brief 68's 250-file run agrees).

Ruled out, with evidence:

- **`real.c`'s `endian`** (`:503-515`, `:547-559`): its words are built from two 16-bit halves, so masking them with
  `0xffffffff` changes nothing; `real.o` built `-O2` is identical with and without that change.
- **A 64-bit host config** (`HOST_BITS_PER_LONG 64`, which makes `HOST_WIDE_INT` 64-bit; what #397's dropped xm files
  did): output becomes the same every run and the high words right, but `endian`'s sign extension (`real.c:570-581`)
  then prints words like `0xffffffff8b60c8b3`, and code generation changes (`mov r4, r0, lsr #31` becomes `cmn`,
  `movgt`, `movle` in `strtod.c` and `ecvtbuf.c`). Any host-config work must keep `HOST_WIDE_INT` at 32 bits
- **`-fsanitize=address,undefined`** (an earlier step here) doesn't report this: the bytes are uninitialised, which
  neither sanitizer checks.

## What #397 changed (brief 67, 2026-12-14)

Line numbers in this section are at #397's rework `f92bf0b` (fork branch `feat/agbcc-built-on-macos`, stacked on #395).

- **#397 no longer builds `agbcc_arm` on a Mac.** Its first version (`f674655`) did, at `toolchains.py:999-1062` and
  `:1128-1175`: hand-made `gcc_arm/config/<host>/xm-aarch64.h` and `xm-x86_64.h` with `HOST_BITS_PER_LONG 64`,
  `configure` edited by string replacement, and `config.guess`/`config.sub` fetched unpinned from gcc-mirror's
  master. All of it was dropped. Those xm files would have changed `agbcc_arm`'s code (see "Ruled out"), so a Mac
  build must not come back that way.
- **So a Mac has no `agbcc_arm` now**: agbcc's Mac folder holds only `bin/agbcc` and `include/`.
  `tests/test_gba.py:640` (`test_the_arm_judge_matches_arm_code_too`) skips when agbcc's folder has no
  `bin/agbcc_arm` (`:636-639`); on Linux it still runs pret's release's `agbcc_arm`.
- None of this changes this brief's PR, which is to pret. It matters for "Afterwards".

## What the PR does

`c9378dc` ported to `gcc_arm`: every place that reads or writes a `CONST_DOUBLE`'s real value copies the ints one
element at a time. From round 2 the six places `c9378dc` also changed use its added lines unchanged
(`69-agbcc-arm-doubles-differ-every-run.diff`):

- `gcc_arm/real.h`: `REAL_VALUE_FROM_CONST_DOUBLE` (the comment above `CONST_DOUBLE_LOW` is left as it is, as
  `c9378dc` left it in `gcc/`).
- `gcc_arm/emit-rtl.c` (`init_emit_once`).
- `gcc_arm/varasm.c`: `immed_real_const_1`'s search and store (not reached for a 64-bit `double`, but `c9378dc` changed
  them too), `decode_rtx_const`, `output_constant_pool`.
- `gcc_arm/config/arm/arm.c` (`output_move_double`) and `gcc_arm/config/arm/arm.md` (the two `consttable` patterns):
  ARM-only, no counterpart in `c9378dc`.

Not changed: `config/arm/thumb.md:1126` and `:1148` have the same `bcopy`s but aren't built for `--target=arm-elf`,
nor are the dated copies (`arm_990720.md`, `thumb_981111.md`). Round 1's `PR.md` asked pret about `thumb.md`;
round 2 dropped the question to keep the text short.
No host config change, no `build.sh` change, nothing in `gcc/`. No code was taken from another fork, so no
`Co-authored-by:` (RetroReversing's fork does something similar in decompdecomp, `_AGBCC_ARM_EDITS` at its
`src/decompnet/toolchains.py:1704-1715`; this follows pret's own `c9378dc` instead).

## Check before you start

- Search pret/agbcc's issues and PRs for an earlier report. Done 2026-12-14 by the user (`gh issue list --repo
  pret/agbcc --state all --search agbcc_arm`, the same with `double`, and `gh pr list ... --search agbcc_arm`): none.
  The hits were #69 (a build error), #87 (build warnings and a ROM compare), #92 (Thumb register-offset addressing),
  and PRs #94, #95, #63, #51, none about constants.
- Confirm pret's master is still `da598c1` (`do.sh` prints it). If it moved, check the diff still applies and the line
  numbers above.

## Where the work happens

The work directory is `~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run`. It holds:

- `69-agbcc-arm-doubles-differ-every-run.diff`, `do.sh`, `COMMIT.txt`, `PR.md`.
- `check.sh`: compiles every `.i` in a folder N times with a given `agbcc_arm`, and reports files that differ between
  runs or from a reference folder (`sh check.sh <agbcc_arm> <runs> <folder of .i> <output folder> [<reference>]`).
- `corpus/in/` (every `.c` in `libc/` except `mallocr.c`, 232 files, preprocessed with `libc/Makefile:25-27`'s flags),
  `corpus/four/` (`dtoa`, `ecvtbuf`, `mprec`, `strtod`), `corpus/linux/` (the fixed compiler's Linux output for each,
  the reference). `corpus.tar` is the same, as it arrived.
- `first-attempt/`: the first attempt's files and clone.

`do.sh`, in order (`|` you run, `:` only the user runs; the session that prepared this couldn't run a Mac build or
reach GitHub over SSH, so the user ran all of it):

```text
| mkdir -p ~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run
| cd ~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run
| git clone git@github.com:risner/agbcc.git agbcc
| cd agbcc
| git remote add upstream https://github.com/pret/agbcc.git
| git fetch upstream
| git merge --ff-only upstream/master
| git log --oneline -1 upstream/master
| git switch -c arm-double-constants
| git apply ../69-agbcc-arm-doubles-differ-every-run.diff
| git diff --stat
| cp -R ../agbcc ../build
| cd ../build/gcc_arm
| ./configure --target=arm-elf --host=i386-linux-gnu
| gmake cc1
| cd ../../agbcc
| script ../small.log sh ../check.sh ../build/gcc_arm/cc1 10 ../corpus/four ../out-small ../corpus/linux
| script ../full.log sh ../check.sh ../build/gcc_arm/cc1 2 ../corpus/in ../out-full ../corpus/linux
: git add -u
: git commit -F ../COMMIT.txt
: git push -u origin arm-double-constants
: gh pr create --repo pret/agbcc --base master --head risner:arm-double-constants --title "Fix agbcc_arm's double and float constants on 64-bit hosts" --body-file ../PR.md
```

The build happens in `../build` so the clone stays clean for the commit. `--host=i386-linux-gnu` doesn't build for
Linux or use Rosetta: it only picks `gcc_arm/config/i386/xm-i386.h` (the type sizes the source assumes), and the build
uses the computer's own `cc`, so on a Mac the result is a native arm64 program. The old `configure` doesn't know an
arm64 Mac, and `build.sh` says the same on every computer. The branch starts from pret's master:
independent of briefs 66 and 68.

## Tests

- **Linux x86-64, done 2026-12-14** (GCC 13, `da598c1`): with the fix, all 232 files give the same output on every
  run (10 runs of the four, 2 of the rest). 10 files change: every changed constant had a high word of 0 or an
  address before and is right now; the other 222 files are byte-identical. Instructions change in `dtoa.c`,
  `s_scalbn.c` and `sf_scalbn.c` only (register choice and pool offsets, from constants that used to look equal).
- **The user's Mac, done 2026-12-14** (arm64, Apple clang, `build/gcc_arm/cc1`): `small.log` (the four files, 10 runs)
  and `full.log` (232 files, 2 runs): 0 differ between runs, 0 differ from `corpus/linux/`, 0 failed. `misc_dprintf`
  matches Linux too, so the `cse.c` signed overflow (brief 68) doesn't change `agbcc_arm`'s output on this corpus.
- **CI**: pret's only workflow (`.github/workflows/build.yml:3-6`) runs on pushes to `master` and on pull requests,
  so pushing the branch to the fork runs nothing. It runs on #96 itself (Linux and macOS builds) once a pret
  maintainer approves it; on 2026-12-14 `gh pr checks 96 --repo pret/agbcc` showed "no checks reported", which is
  what a run waiting for approval looks like. Check with `gh run list --repo pret/agbcc --branch arm-double-constants`.

## Deliverables

`do.sh`, the diff, `COMMIT.txt` and `PR.md`, in the work directory, plus `small.log` and `full.log` from the Mac run.
`PR.md` uses the README's four sections, states the facts (the cause, the `c9378dc` precedent, the Linux results) and
asks pret one question (`thumb.md`).

## The first attempt (2026-12-14, superseded)

Kept in `first-attempt/` for the record; nothing from it is used. It masked `endian`'s words with `0xffffffff`
(`real.c:506`, `:515`, `:550`, `:559`), which changes no machine code. Its tests compared nothing (the logs hold
`cc1`'s timing output only), its `do.sh` used bash syntax, and the "stable" `0x400004, 0x509f79fb` it reported is
itself a wrong value. It also called the two `ecvtbuf.c` constants that still changed "denormals, a separate
emulator issue": they were -1.0 and 1e-4 with garbage high words, this same bug. Its `PR.md` named "pret/agbcc#69",
which is this brief's number, not a pret issue.

## Watch out

pret's deploy rebuilds `agbcc.tar.gz` on every push to master, so merging this changes its sha256 (brief 66's "Watch
out"). decompdecomp pins it twice (`src/decompnet/toolchains.toml:987` for `[agbcc]` and `:1015` for `[old_agbcc]`,
at #397's `f92bf0b`), so a decompdecomp PR has to re-pin both once this merges: brief 70. Merging it changes only
`agbcc_arm`'s output, not `agbcc`'s or `old_agbcc`'s.

## Afterwards (not this brief)

- **A decompdecomp brief to make `agbcc_arm` selectable**, once this is merged and a game needs it. Find a GBA game
  or decomp that uses `agbcc_arm` first: none was found on 2026-12-13. Line numbers at #397's `f92bf0b`:
  - Its own `[agbcc_arm]` toolchain, as #395 did for `old_agbcc`: a folder that also holds `agbcc` is read as
    agbcc's (`kits/owncompiler.py`).
  - Linux: pret's release, keeping only `bin/agbcc_arm` and `include/` (`keep`, as `[old_agbcc]` does at
    `toolchains.toml:1016`).
  - Mac: built from pret's source with `build.sh`'s own `--host=i386-linux-gnu` (a Mac build that way works; the
    first attempt made an arm64 one), once this fix is in pret and the `cse.c` overflow (brief 68, #95) is fixed in
    `gcc_arm/cse.c:5719-5724` too (68's item 2; check #95 includes it). Never with a 64-bit
    `HOST_WIDE_INT`, and not with decompdecomp editing `configure`. `_build_agbcc` (`toolchains.py:992`) builds one
    program per part (`program`), but only from `gcc/`; `gcc_arm/` needs its own configure step.
  - The console's compiler list (`consoles/gba/__init__.py`, after #395's `old_agbcc`), removing `agbcc_arm` from
    its "Not yet" (`:23`), and a way to give ARM-mode functions it.
  - Make `tests/test_gba.py:640` run on a Mac too.
- **Brief 66**: its universal macOS archive includes `agbcc_arm`; once this is merged, and the `cse.c` overflow is
  fixed in `gcc_arm/` too, the Mac `agbcc_arm` should match Linux.
