# Fix 95: wibo has no EnumSystemLocalesEx, so Visual C++ 2010 can't link /GL code

Severity: medium. Read 00-README.md first, but **this brief's repository is decompals/wibo, not decompdecomp**: the README's clone,
`uv sync`, ruff and pytest steps don't apply. Read wibo's `AGENTS.md` for its build, tests and style. Written against wibo main
`f951cde` (2026-12-22). Branch: `enum-system-locales-ex`.

**Status: done.** wibo PR #180 merged on 2026-12-23 as `ddca376`. wibo 1.3.0 doesn't have it: it needs the next release. Briefs 96 and
97 refer to this one's rules and its Wine path. The rest of this brief is as it stood before the merge.

## No Wine code

**Wine's code can't be used here, not even a few lines.** Wine is LGPL and wibo is MIT.

- Don't open Wine's source or its tests, for this function or any near it, and don't search the web for how Wine does it.
- Write it from Microsoft's documentation and from wibo's own code. **Running** a test under Wine to see what comes back is fine.
- It must not look taken from Wine either: use wibo's own helpers, names and structure, and your own words in comments and tests. If it
  could be mistaken for Wine's, write that part again from the documentation. Renaming or reordering copied code doesn't make it
  yours.
- If you have seen Wine's code for this, say so in `NOTES.md` and tell the user before going on.

## The problem

With `/GL`, the linker of Visual C++ 2010 and 2010 SP1 stops under wibo:

    call reached missing import EnumSystemLocalesEx from kernel32

All 108 `/GL` cases of `repro/wibo-link-matrix.py` stop there, on Linux and macOS (brief 85). The user told wibo's maintainers they'd
send a PR for it, and a PR was preferred over an issue. No open PR adds it (checked 2026-12-22).

## What the PR does

Add `EnumSystemLocalesEx` to `dll/kernel32/winnls.cpp` and `winnls.h`, next to `EnumSystemLocalesA`, which already calls the guest
back with its one locale, `00000409`. The new one gives `en-US`, the name `GetLocaleInfoEx` takes. The callback's type goes beside
`LOCALE_ENUMPROCA`: the build makes `call_...` for it, as for that one.

Take the signature, the flags and the errors from Microsoft's documentation, and check them under Wine:
- What does it return when the callback stops it? `EnumSystemLocalesA` returns the callback's answer: don't copy that unchecked.
- Which flags and arguments are refused, and with which error?

Nothing else goes in. wibo adds a function when a program calls it, not before.

**It should be enough.** Tried on 2026-12-22 on the user's Mac with a throwaway stub: 2010 SP1 linked one small `/GL` function, and the
DLL differed from Wine's in 16 bytes, which look like the timestamps. Check that with the matrix: one function isn't proof.

## Test

Add to `test/test_locale_ex.c`: the callback is called with `en-US` and the caller's `lParam`, it can stop the listing, and what's
refused. Run it under Wine first, as `AGENTS.md` asks, then under wibo:

- Wine on the user's Mac: `/Applications/Wine Staging.app/Contents/Resources/wine/bin/wine`.
- Wine lists many locales. The test must pass on both, so check that `en-US` is among them, not that it's the only one.
- Then `repro/wibo-link-matrix.py --only 10.0SP1` with the new wibo, and one version that worked before.

## What to deliver

Keep it small: about the size of wibo's #172 or #165. No comments that say what the code says.

- The diff, applied to a clean clone, formatted with `clang-format`.
- `do.sh`, as 00-README.md says, for a fork of wibo.
- **`NOTES.md` instead of `PR.md` and `COMMIT.txt`.** The user writes the PR and the commit message themself. Give them facts to write
  from, as a short list: what failed and with which program, what it does now, what was run and the result. No finished
  sentences to paste, no tables.

Don't post anything, and don't open an issue as well: the PR is enough.

## Not in this PR

- `EventRegister`, which Visual C++ 2017 stops at: brief 97.
- Using it in decompdecomp: brief 85, once wibo has a release with it.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
