# Fix 68: agbcc built with clang (every Mac) gives different code from pret's Linux release

**Status (2026-12-22): pret/agbcc PR #95 is open and not expected to merge.** pret isn't taking new
PRs, and there's nothing to follow up. decompdecomp doesn't need it: #397
applies the same fix itself when it builds agbcc on a Mac (`_AGBCC_CSE_EDITS`, fix 1 here).
**2026-12-28:** the same PR goes to our own fork, `decompteam/agbcc`, from the same branch. Then briefs 07 and 70.

Severity: medium-high. Read 00-README.md first, but **this brief's repository is pret/agbcc, not decompdecomp**, like
brief 66: the README's clone, `uv sync`, ruff and pytest steps don't apply, and this brief gives its own commands. Its
deliverables and who-runs-what rules do apply. Line numbers here are at pret/agbcc `da598c1` (master on 2026-01-20,
still the newest commit on 2026-12-13). Branch: `cse-signed-overflow` (pret has no branch-name rule).

## Why

The same C source can compile to different code depending on which compiler agbcc itself was built with. pret's
Linux release is built with GCC. Every Mac build is made with Xcode's clang: pret's CI macOS job, brief 66's
universal binaries and brief 67's build at install time. So a function can match on Linux and not on a Mac, or the
other way round. In decompdecomp that means a Mac user's agents could keep editing correct C because it doesn't
match, or record a "match" that fails everywhere else. A ROM built on a Mac can also have a different SHA1 from one
built on Linux.

Brief 66's round 3 found it. PR #94's update is **on hold** until this is understood (66's work folder,
`~/tmp/decomp-PC/prs/66-agbcc-upstream-macos-release`, holds round 3: commit `3b42178` on the fork's
`ci/macos-release-3` branch, and its `PR3.md`).

## What was found (check each)

- **One function in 250 files.** Brief 66 compiled 250 preprocessed files with `-O2` (every libc source, `fp-bit.c`,
  16 `libgcc2.c` functions and brief 63's check file) using Mac-built and Linux-built agbcc. `agbcc` and `old_agbcc`
  differ only in libc's `misc/dprintf.c`, function `get_number` (`libc/misc/dprintf.c:174-212`), at
  `x = (x ^ 0x80000000L) - 0x80000000L;` (`:203`). Linux builds the constant `0x80000000` twice; the Mac build makes it
  once and reuses it, so it picks other registers, adds `push {r4}`, and is one instruction (2 bytes) shorter. The
  results are in 66's work folder: `corpus3/in/libc_misc_dprintf.i` (the input), `corpus3/agbcc/libc_misc_dprintf.s`
  (pret's Linux release output, with `@` comments removed) and `mac3-dprintf-*.s` (the Mac's).
- **It's the compiler agbcc is built with, not macOS.** On Linux, agbcc built with clang 18 gives exactly the Mac's
  output, for both `agbcc` and `old_agbcc`. Built with GCC 13 plus `-fwrapv`, it does too. The Mac's output is the
  same in both runs, in both halves of the universal binary, and from a native build on an Intel Mac.
- **The cause: signed overflow in `cse.c`.** `gcc/cse.c:5488-5493`:

  ```c
  if (const_arg1 != 0 && GET_CODE (const_arg1) == CONST_INT
      && INTVAL (const_arg1) < 0
      && - INTVAL (const_arg1) >= 0
      && GET_CODE (folded_arg1) == REG)
    {
      rtx new_const = GEN_INT (- INTVAL (const_arg1));
  ```

  The comment above it (`:5478-5487`) says the `- INTVAL (const_arg1) >= 0` test is there to skip the smallest
  negative number, `INT_MIN`. That only works if negating `INT_MIN` wraps around to `INT_MIN`, which C leaves
  undefined (`HOST_WIDE_INT` is `int32_t` here, `gcc/machmode.h:30-31`). GCC assumes the overflow can't happen and
  treats the test as always true, so its build goes on with `INT_MIN` (`0x80000000`). clang, and GCC with `-fwrapv`,
  wrap the value and skip it, as the comment intends. Compiling only `cse.c` with `-fwrapv` gives the Mac's output;
  doing the same for `fold-const.c`, `combine.c`, `stor-layout.c` or `tree.c` changes nothing. `gcc_arm/cse.c:5719-5724`
  has the same test, for `agbcc_arm`; it didn't trigger in the 250 files.
- **Other signed overflows, harmless in the 250 files.** A GCC build with `-fsanitize=signed-integer-overflow`
  compiling `dprintf.c` reports 11 overflows, at `cse.c:2948`, `cse.c:3710`, `cse.c:5493`, `fold-const.c:276`,
  `fold-const.c:6053`, `combine.c:3966`, `combine.c:9639`, `stor-layout.c:1187` (twice), `tree.c:1261` and
  `tree.c:1324`. Only `cse.c:5491` changed any output in the 250 files.
- **Not uninitialized heap memory, not `qsort`.** With glibc's `MALLOC_PERTURB_` set to 0, 1, 85, 165 or 255,
  the Linux output doesn't change. Every compare function agbcc passes to `qsort` breaks ties already
  (`gcc/global.c:605`, `gcc/local-alloc.c:1447` and `1487`, `gcc/loop.c:6753`).
- **Both fixes work, tested on Linux with GCC 13 and clang 18 builds, over the 250 files:**
  - *Keep pret's current output* (what GCC does today, written as defined C): remove the `- INTVAL (const_arg1) >= 0`
    line, and negate without overflow:
    `rtx new_const = GEN_INT ((HOST_WIDE_INT) (0U - (unsigned int) INTVAL (const_arg1)));`.
    Both builds match pret's release on all 250 files.
  - *What the comment intends*: replace the test with
    `&& INTVAL (const_arg1) != (HOST_WIDE_INT) (1U << (HOST_BITS_PER_WIDE_INT - 1))`.
    Both builds give the Mac's output, so `get_number` changes from pret's current release and the other 249 files
    stay the same.

## The decision: which output is right

The right output is the one the games were built with, and pret's matching GBA decomps are the evidence. List pret's
GBA decomps that build with agbcc (`gh search repos --owner pret agbcc`, or their READMEs/INSTALL.md), and for each
one that builds a full matching ROM without a base ROM, build it twice, with agbcc built from each fix, and run its
own compare target (`gmake compare` or what its INSTALL.md says):

- If every decomp matches with *keep pret's current output* and any fails with *what the comment intends*, the games
  were built with the GCC behaviour: take the first fix.
- If one matches only with *what the comment intends*, that's the games' behaviour: take the second fix. pret's Linux
  output changes then, so every decomp must still match with it.
- If both match everywhere (likely, since this is rare), take *keep pret's current output*: it changes nothing for
  Linux users or anything already matched against pret's release, and it makes Mac builds the same as Linux.

A decomp can only tell the fixes apart if its C reaches the overflow, so check that before trusting "both match".
The check at `gcc/cse.c:5488-5493` only fires when the compiler works with the constant `INT_MIN`, so grep each
decomp's C (its `src/` and `include/`) for the spellings that make it: `0x80000000` (which also finds `0x80000000L`
and `0x80000000U`), `INT_MIN` and `1 << 31`. A hit is only a candidate: the constant must also reach that code in
`cse.c`. So compile each file with a hit using both fixed builds of agbcc, and count the files whose output differs.
Report the hits and the files that differ for each decomp. If no file differs anywhere, the decomp builds can't
decide: say so, and take *keep pret's current output* as the default that changes nothing for Linux users, not as the
proven answer.

Also build each decomp with a GCC `-fwrapv` agbcc. Any ROM that changes points to one of the other overflow sites,
since `-fwrapv` covers all of them. Tell the user what you found before writing the diff.

## What the PR does

1. **`gcc/cse.c:5488-5493`**: the fix chosen above. This covers both `agbcc` and `old_agbcc`, which are built from the
   same `gcc/` sources (`gcc/Makefile:61-68`, `old` adds `-DOLD_COMPILER`).
2. **`gcc_arm/cse.c:5719-5724`**: the same fix for `agbcc_arm`. Check that `gcc_arm`'s `HOST_WIDE_INT` is the same
   `int` there (`gcc_arm/machmode.h:29-37` with `gcc_arm/config/i386/xm-i386.h`) and that the `0U - (unsigned int)`
   cast is right for it.
3. **A comment** at each place saying why, in pret's voice: the original test relied on signed overflow, so GCC and
   clang builds of agbcc gave different code.
4. **Nothing else.** The other overflow sites stay as they are unless the decomp builds show one matters; list them in
   `PR.md`.

## Check before you start

- Search pret/agbcc's issues and PRs for an earlier report (`gh issue list --repo pret/agbcc --state all --search
  clang`, the same with `macos`, `overflow` and `fwrapv`, and the same with `gh pr list`). Brief 66 found none about
  this on 2026-12-13.
- Confirm the line numbers above at today's pret master.
- Reproduce on Linux in your own workspace first: build `gcc/` twice (`gmake -C gcc -j1 CC=gcc` and
  `gmake -C gcc -j1 CC=clang`, with `gmake -C gcc clean` between), preprocess `libc/misc/dprintf.c` with libc's
  flags (`libc/Makefile:25-27`), compile it with each `agbcc -O2`, and compare.

## Where the work happens

The work directory is `~/tmp/decomp-PC/prs/68-agbcc-built-with-clang-gives-different-code`. The fork already exists
(brief 66):

```text
| mkdir -p ~/tmp/decomp-PC/prs/68-agbcc-built-with-clang-gives-different-code
| cd ~/tmp/decomp-PC/prs/68-agbcc-built-with-clang-gives-different-code
| git clone git@github.com:risner/agbcc.git agbcc
| cd agbcc
| git remote add upstream https://github.com/pret/agbcc.git
| git fetch upstream
| git merge --ff-only upstream/master
| git switch -c cse-signed-overflow
| git apply ../68-agbcc-built-with-clang-gives-different-code.diff
```

The branch starts from pret's master, not from brief 66's `macos-release`: the two PRs don't depend on each other.

## Tests

- **Linux, in your workspace**: GCC and clang builds of the fixed source both give identical results for the 250 files
  (brief 66's `corpus3/in/*.i`, run from 66's work folder with `sh compare3.sh <folder> native`). With the
  first fix, both builds must also match pret's release on all of them.
- **The user's Mac**: `sh build.sh` in a scratch copy of the fixed branch, then 66's `compare3.sh` against its
  `corpus3/`, logged with `script`. With the first fix, `agbcc` and `old_agbcc` give 250 of 250 the same. `agbcc_arm`
  can still differ on `mprec.c` from its garbage-`double` bug (see "Not in this PR").
- **The decomp builds** from "The decision", with each one's result in `PR.md`.
- **CI on the fork**: as in brief 66, from a test branch and a PR inside risner/agbcc.

## Deliverables

`do.sh`, the diff, `COMMIT.txt` and `PR.md`, in the work directory. pret has no pull request template: `PR.md` uses
the README's four sections. Like brief 66's `PR3.md`, `PR.md` states the facts and asks pret at most one question.
The commands that only the user runs:

```text
: git add -u
: git commit -F ../COMMIT.txt
: git push -u origin cse-signed-overflow
: gh pr create --repo pret/agbcc --base master --head risner:cse-signed-overflow --title "{title}" --body-file ../PR.md
```

## Watch out

- pret's deploy rebuilds `agbcc.tar.gz` on every push to master, so merging this changes its sha256 even when its code
  doesn't change (brief 66's "Watch out"). decompdecomp pins that sha256 (`src/decompnet/toolchains.toml:978` at
  `19328fd`).
- The 250 files are libc and libgcc, not game code. The decomp builds are the real evidence; don't decide from the
  250 files alone.

## Afterwards

- **Brief 66**: once this is merged (or pret says which output is right), update round 3's `PR3.md`: its first
  "Not in this PR" item becomes a line pointing to this PR (#95), if #94 is still open
  (brief 66's Status says how).
- **Brief 67** (PR #397) is decided: it applies fix 1 (*keep pret's current output*) to the pinned source at build
  time, because decompdecomp needs a Mac build that gives the same code as the Linux release everyone else uses,
  whichever way pret decides. Checked on 2026-12-13 on Linux with clang 18: clang-built `agbcc` and `old_agbcc` both
  differ from pret's release on `dprintf.c`, and with fix 1 both are byte-identical. If pret takes fix 2 instead,
  tell the user: decompdecomp's Linux pin and its Mac edit then have to change together. Don't change 67 here.

## Not in this PR

- **`agbcc_arm`'s garbage `double` constants**: brief 69. A different bug: on any 64-bit computer, pret's own release
  included, some `double` constants change from run to run.
- **decompdecomp noticing this kind of difference**: when a GBA function is close but doesn't match on a Mac,
  compiling the same C with the Linux-built agbcc (through the Mac's Linux runner) would tell a compiler difference
  from wrong C. It's worth its own brief if differences remain after this fix.
