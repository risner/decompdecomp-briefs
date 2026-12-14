# Fix 69: agbcc_arm writes garbage into some `double` constants on 64-bit computers

Severity: medium. Read 00-README.md first, but **this brief's repository is pret/agbcc, not decompdecomp**, like briefs
66 and 68: the README's clone, `uv sync`, ruff and pytest steps don't apply, and this brief gives its own commands. Its
deliverables and who-runs-what rules do apply. Line numbers here are at pret/agbcc `da598c1` (master on 2026-01-20,
still the newest commit on 2026-12-13). Branch: `arm-double-constants` (pret has no branch-name rule).

## Why

`agbcc_arm` (pret's ARM-mode compiler, `gcc_arm/`) writes part of a 64-bit host address into the low word of some
`double` constants, so its output changes from run to run. Brief 66's round 3 found it on Macs. Reproduced on
2026-12-13 on Linux x86-64, **with pret's own released `agbcc_arm`** (`agbcc.tar.gz`, sha256 `bcf0197e…`) and with
one built the way `build.sh:21-22` does (`./configure --target=arm-elf --host=i386-linux-gnu && make cc1`, GCC 13).
libc's files, preprocessed with libc's flags (`libc/Makefile:25-27`) and compiled `-O2 -fno-builtin` three times
each:

| File | Release | GCC-built |
|---|---|---|
| `dtoa.c` | changes between runs | changes between runs |
| `ecvtbuf.c` | changes between runs | changes between runs |
| `mprec.c` | changes between runs | changes between runs |
| `strtod.c` | same every run | same every run |

A difference, from `dtoa.c`'s two runs of the release:

```text
< 	.long 0x55af, 0x509f79fb	@ double 4.65466459622108131727e-310
> 	.long 0x5651, 0x509f79fb	@ double 4.68904092803471872878e-310
```

The changing word looks like the top half of a heap address on a 64-bit Linux (it moves with address-space
randomisation). Brief 68 reported `strtod.c` changing too: check with your own runs.

Nothing in decompdecomp can select `agbcc_arm` today. A matching decomp can't use it for any C with such a constant,
since its output isn't even the same twice. Brief 67 dropped decompdecomp's Mac build of it until this is fixed (next
section).

## What #397 changed (brief 67, 2026-12-14)

Line numbers in this section are at #397's rework `f92bf0b` (fork branch `feat/agbcc-built-on-macos`, stacked on #395).

- **#397 no longer builds `agbcc_arm` on a Mac.** Its first version (`f674655`, no longer on the fork's branch; ask
  the user if you need it) did, at `toolchains.py:999-1062` and `:1128-1175`: hand-made
  `gcc_arm/config/<host>/xm-aarch64.h` and `xm-x86_64.h` with `HOST_BITS_PER_LONG 64`, `configure` edited by string
  replacement, and `config.guess`/`config.sub` fetched unpinned from gcc-mirror's master. All of it was dropped, so
  none of it lands. Those xm files describe exactly the 64-bit host this bug needs: weigh them when you look at a
  host-config fix (step 3 below).
- **So a Mac has no `agbcc_arm` now**: agbcc's Mac folder holds only `bin/agbcc` and `include/`.
  `tests/test_gba.py:640` (`test_the_arm_judge_matches_arm_code_too`) skips when agbcc's folder has no
  `bin/agbcc_arm` (`:636-639`); on Linux it still runs pret's release's `agbcc_arm`.
- None of this changes this brief's PR, which is to pret. It matters for what comes after it ("Afterwards").

## What to find out

1. **Where the host address comes from.** `build.sh` configures `gcc_arm` for an i386 host (`--host=i386-linux-gnu`),
   which picks `gcc_arm/config/i386/xm-i386.h` (with `gcc_arm/machmode.h:30-37`, where `HOST_WIDE_INT` is `long` or `int` by the host sizes): 32-bit `long` and pointers, on a
   computer where they're 64-bit. Find where a `double` constant is written as target words
   (`REAL_VALUE_TO_TARGET_DOUBLE` and what it uses, `gcc_arm/real.h`, `gcc_arm/real.c`, the ARM backend's
   `config/arm/`), and which value is wrong: an uninitialised word, a pointer stored in a `long`, or a union read at
   the wrong size. Build with `-fsanitize=address,undefined` and run `dtoa.c` to see it.
2. **Whether `gcc/` (agbcc, old_agbcc) has the same code.** Brief 68's 250-file run found no run-to-run difference for
   `agbcc` or `old_agbcc`, but check whether the same path exists and is just not reached.
3. **The smallest fix**: in the code that writes the words, or the host config (`xm-i386.h` sizes matching a 64-bit
   host). It must leave every constant that's right today unchanged: the correct words don't depend on the host.

## What the PR does

The fix found above, with a comment saying why, in pret's voice. Nothing else. If the fix is in the host config, keep
`build.sh`'s `--host=i386-linux-gnu` working for every platform pret's CI builds on. Real 64-bit Darwin host support
in `gcc_arm` (what #397's dropped xm files did) is what a Mac build of `agbcc_arm` would need later: if your fix
comes close to it, ask the user whether it goes in this PR or its own, and don't add it unasked.

## Check before you start

- Search pret/agbcc's issues and PRs for an earlier report (`gh issue list --repo pret/agbcc --state all --search
  agbcc_arm`, the same with `double`, and `gh pr list`).
- Confirm the line numbers above at today's pret master.
- Reproduce in your own workspace first: the table above, from pret's release and from a build of your own.

## Where the work happens

The work directory is `~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run`. The fork exists (brief 66):

```text
| mkdir -p ~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run
| cd ~/tmp/decomp-PC/prs/69-agbcc-arm-doubles-differ-every-run
| git clone git@github.com:risner/agbcc.git agbcc
| cd agbcc
| git remote add upstream https://github.com/pret/agbcc.git
| git fetch upstream
| git merge --ff-only upstream/master
| git switch -c arm-double-constants
| git apply ../69-agbcc-arm-doubles-differ-every-run.diff
```

The branch starts from pret's master: independent of briefs 66 and 68.

## Tests

- **Linux, in your workspace**: with the fix, `dtoa.c`, `ecvtbuf.c`, `mprec.c` and `strtod.c` give the same output in
  ten runs each, and the constants that were right before are unchanged (the high words in the diff above don't
  change; only the low word stops moving). Then brief 66's 250 files (`corpus3/in/*.i` in 66's work folder) with the
  fixed `agbcc_arm`: every file the same in two runs.
- **The user's Mac**: `sh build.sh` in a scratch copy, then the same runs, logged with `script`.
- **CI on the fork**: as in brief 66.

## Deliverables

`do.sh`, the diff, `COMMIT.txt` and `PR.md`, in the work directory. `PR.md` uses the README's four sections, states the
facts (the table, the cause) and asks pret at most one question. The commands that only the user runs:

```text
: git add -u
: git commit -F ../COMMIT.txt
: git push -u origin arm-double-constants
: gh pr create --repo pret/agbcc --base master --head risner:arm-double-constants --title "{title}" --body-file ../PR.md
```

## Watch out

pret's deploy rebuilds `agbcc.tar.gz` on every push to master, so merging this changes its sha256 (brief 66's "Watch
out"). decompdecomp pins it twice (`src/decompnet/toolchains.toml:987` for `[agbcc]` and `:1015` for `[old_agbcc]`, at
#397's `f92bf0b`), so a decompdecomp PR has to re-pin both once this merges: brief 70.

## Afterwards (not this brief)

- **A decompdecomp brief to make `agbcc_arm` selectable**, once this is merged and a game needs it. Find a GBA game
  or decomp that uses `agbcc_arm` first: none was found on 2026-12-13. Line numbers at #397's `f92bf0b`:
  - Its own `[agbcc_arm]` toolchain, as #395 did for `old_agbcc`: a folder that also holds `agbcc` is read as
    agbcc's (`kits/owncompiler.py`).
  - Linux: pret's release, keeping only `bin/agbcc_arm` and `include/` (`keep`, as `[old_agbcc]` does at
    `toolchains.toml:1016`).
  - Mac: built from pret's source, preferably once this fix and real 64-bit Darwin host support are in pret's
    `gcc_arm`, not with decompdecomp editing `configure`. `_build_agbcc` (`toolchains.py:992`) builds one program per
    part (`program`), but only from `gcc/`; `gcc_arm/` needs its own configure step.
  - The console's compiler list (`consoles/gba/__init__.py`, after #395's `old_agbcc`), removing `agbcc_arm` from
    its "Not yet" (`:23`), and a way to give ARM-mode functions it.
  - Make `tests/test_gba.py:640` run on a Mac too.
- **Brief 66**: its universal macOS archive includes `agbcc_arm`; once this is merged it no longer carries the bug.
