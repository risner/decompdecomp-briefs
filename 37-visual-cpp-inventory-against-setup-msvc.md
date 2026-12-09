# Fix 37: add setup-msvc as a source in docs/VISUAL-CPP.md

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Line numbers are at `906cf90` (main on 2026-12-04). It changes only documentation: no tests (00-README.md, "Checks"). Found while comparing `docs/VISUAL-CPP.md`'s build table with https://github.com/jaenster/setup-msvc/, which GitHub Actions workflows can install.

## The problem

`docs/VISUAL-CPP.md` ("The builds decompdecomp has", lines 50-62) lists twelve compiler builds decompdecomp can use, and each one's pack. `src/decompnet/toolchains.toml` pins where each build comes from (line 64). But the document does not say where setup-msvc (https://github.com/jaenster/setup-msvc/) fits: it is a GitHub Action workflow that can install Visual C++ compilers, and CI workflows using it could build games without the user setting up packs themselves.

setup-msvc lists nine builds, every one x86-only, all of which decompdecomp already has with identical cl.exe build numbers:

| VS | Visual C++ | cl.exe build | Architecture |
|---|---|---|---|
| 6.0 | 6.0 | 12.00.8168 | x86 |
| 7.0 | .NET 2002 | 13.00.9466 | x86 |
| 7.1 | .NET 2003 | 13.10.3077 | x86 |
| 8.0 | 2005 RTM | 14.00.50727.42 | x86 |
| 8.0sp1 | 2005 SP1 | 14.00.50727.762 | x86 |
| 9.0 | 2008 RTM | 15.00.21022.08 | x86 |
| 9.0sp1 | 2008 SP1 | 15.00.30729.01 | x86 |
| 10.0 | 2010 RTM | 16.00.30319.01 | x86 |
| 10.0sp1 | 2010 SP1 | 16.00.40219.01 | x86 |

None of these nine is missing from decompdecomp. But setup-msvc is not mentioned anywhere in `docs/VISUAL-CPP.md`, so a reader has no way to know it exists as an alternative way to get these compilers.

## What the fix should do

- Add a short "setup-msvc" section to `docs/VISUAL-CPP.md` after the "Builds that would help next" table (which ends at line 106) and before "Sources" (line 108). Say what setup-msvc is (a GitHub Action that installs Visual C++ compilers), which builds it lists (the nine above, all x86-only, all of which decompdecomp also has), and where to find it (https://github.com/jaenster/setup-msvc/).
- Leave a **blank section** below it, headed "To add" or similar, where the agent working this brief (or a later one) can fill in more setup-msvc builds as they are supported. The blank section should be clearly marked and empty except for a one-line placeholder saying what goes there.

Do not change `toolchains.toml`, do not add a pack, do not add any build decompdecomp doesn't already have. This brief is only the document mention of setup-msvc and the blank section for later expansion.

## Tests to add

None. Documentation only.

## Related

- `docs/VISUAL-CPP.md` lines 48-108: the build table and "Builds that would help next".
- `src/decompnet/toolchains.toml` line 64: where each build comes from.
- setup-msvc: https://github.com/jaenster/setup-msvc/ — fetched 2026-12-07; lists nine x86-only builds through 2010 SP1, all matched by decompdecomp.

## Blank section — to fill out when this brief is worked

Add here any extra setup-msvc-related items to add to `docs/VISUAL-CPP.md` (or other files) when this brief is worked:

- (blank — fill in)
- (blank — fill in)
