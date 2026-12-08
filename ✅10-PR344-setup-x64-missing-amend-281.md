# Fix 10 (amend PR 281): Setup says when a Visual C++ copy has no 64-bit compiler

Severity: low (a missing message). Read 00-README.md for the common ground, with one difference: this is an
amendment to an open PR, not a change on main.

## Where to work

- PR 281, "A 64-bit game can build with your own Visual C++ copy, and test real copies":
  https://github.com/n-delic/decompdecomp/pull/281
- Its branch: `fix/own-copy-x64` on the fork `risner/decompdecomp` (head `7ee9d4c`, based on main `fc03e59`).
  Clone the fork with HTTPS, check out that branch, and make the diff against it. Line numbers below are from main
  at `e37ddd2`; the branch's base is a bit older, so check them there.
- Deliverable: a plain `git diff` against `fix/own-copy-x64`, plus two or three sentences for the PR description.
  Don't commit or push.

## Background: issue #278

https://github.com/n-delic/decompdecomp/issues/278 ("64 bit Visual C++ 2005 detected, but does not work"). A
64-bit game built with Visual C++ 2005 built with the 2017 pack's 64-bit compiler instead of the user's own 2005
copy. The owner's reply blamed the kit reading only 32-bit compilers, which #236 fixed (merged): the kit now reads
both. PR 281 adds the import's hint "set up your own Visual C++ <year> copy with its 64-bit compiler in Setup".

The reporter's follow-up shows the remaining gap: their 2005 `VC/bin` has `cl.exe` but no `x86_amd64` or `amd64`
folder. Their copy has no 64-bit compiler at all (many VS 2005 editions and default installs left the x64
compilers out), so decompdecomp correctly falls back to the 2017 pack. But nothing tells them: Setup accepted
the copy and showed only its build.

## Files

- `src/decompnet/kits/visualcpp.py`
  - `BIN` (:34) and `X64_BIN` (:36): where each target's compiler is looked for.
  - `_bin(base, folders)` (:46-52): the compiler folder for those targets, or None.
  - `locate` (:71-81): accepts a copy with an x86 compiler, or failing that an x64-only one.
  - `compilers` (:104-125): one OwnCompiler per target found (the x64 one's version ends in `-x64`).
  - `verify` (:127-138): today says only "Visual C++ <build>", plus the 16-bit and missing-SDK cases.
- `src/decompnet/toolchains.py:1036`: Setup shows `kit.verify(at)` as each copy's "verified" line.
- `src/decompnet/consoles/pc/scratch.py`: `own_copy` (:503-517) uses only copies for the game's target;
  `cannot_match` (:443-468, which PR 281 extends with the "with its 64-bit compiler" hint).
- `docs/VISUAL-CPP.md`: PR 281 adds which folders hold a copy's 64-bit compiler (step 2 of "how it picks one").
- Tests: `tests/test_kits.py`
  - `make_vc(top, c2, layout)` (:62-74) makes a fake copy; call it twice on the same `top` with `"VC/bin"` and
    `"VC/bin/x86_amd64"` (or `"VC/bin/amd64"`) for a copy with both.
  - Tests that assert verify's exact text and will need updating: `test_an_x64_only_copy_is_offered_and_verified_on_any_platform`
    (:183-192, `== "Visual C++ 9.0.30729.1"` for an x64-only copy) and
    `test_a_2017_copy_finds_the_windows_sdk_beside_it_and_says_when_it_cant` (:272-281,
    `== "Visual C++ 19.16.27023.0"` for an x86-only 2017 copy). Also :307 (16-bit) and :275 (no SDK).
  - PR 281's `tests/test_real_visualcpp.py` prints `kit.verify(copy)` for real copies.

## What the change should do

- In `verify`, after the build (and alongside the SDK message), say which target is missing:
  - a copy with a 32-bit compiler but no 64-bit one (`_bin(folder, X64_BIN) is None`): 64-bit games can't use it;
    name the folders looked for (`bin/x86_amd64` or `bin/amd64` up to 2015, `bin/Hostx86/x64` or `bin/Hostx64/x64`
    from 2017) and say to install Visual C++ again with its x64 compilers to get one;
  - an x64-only copy (`_bin(folder) is None`, which `locate` allows): 32-bit games can't use it.
  - Keep the build name first (Setup and tests read it), and keep the rule from the :183 test: no runner or
    platform reason (nothing about wibo or wine), on any platform.
  - Copies older than 2005 (c2.dll major below 14) had no 64-bit compiler from Microsoft; don't nag about those.
- Mention it in the docs PR 281 already edits (`docs/VISUAL-CPP.md`, step 2): Setup says when a copy has no 64-bit
  compiler.
- Optional: PR 281's `cannot_match` hint could say, when the user already has a copy of the game's version but
  without an x64 compiler, that their copy has none (instead of "set up your own copy"). Only if it stays simple:
  `kits.compilers(("visualcpp",))` lists the copies, and `scratch.rich_version` maps a copy's build to its version.

## Tests to add or change

- A 2005 copy (`make_vc(..., "14.0.50727.42", "VC/bin")`) with no x64 folder: verify starts with
  "Visual C++ 14.0.50727.42" and says 64-bit games can't use it.
- The same copy plus `VC/bin/x86_amd64`: no such sentence.
- An x64-only copy: says 32-bit games can't use it, and still no runner/platform reason (update the :183 test's
  exact assertion to a prefix or `in` check).
- A copy older than 2005 (e.g. `"12.0.8168.0"`, Visual C++ 6.0): no 64-bit sentence.
- Update the :272-281 test (a 2017 copy with only `bin/Hostx86/x86`) for the new sentence.
- `uv run pytest -q tests/test_kits.py tests/test_pc.py` passes.

## For the PR description

A few lines tying it to #278: the import already falls back correctly when a copy has no 64-bit compiler; Setup
now says so when the copy is added, so the user knows to reinstall with the x64 compilers instead of wondering why
their copy isn't used.
