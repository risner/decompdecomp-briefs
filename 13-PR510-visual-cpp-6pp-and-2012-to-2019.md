# Feature 13: games of Visual C++ 6.0's Processor Pack, 2012, 2013, 2015, 2017's earlier updates and 2019 build with their own compiler

Severity: high for those games. **One PR for all of them.** Read 00-README.md first for setup, tests and the deliverables. Line numbers are at `6f7a332`
(main on 2026-12-30). From completed study 41 (`~/tmp/decomp-PC/prs/✅41-visual-cpp-2012-to-2022-phase-d/`), whose `prototype.diff` does this for trying: every compiler below was
installed by decompdecomp's own installer, unchanged, and took the demo through import, matching and an identical rebuild. If that
folder isn't on your computer, do that check again for each compiler, starting with whether wibo runs the Processor Pack. Branch: `feat/visual-cpp-6pp-and-2012-to-2019`.

## Why

| A game built with | Builds today with | Same code, functions of 32 bytes or more |
|---|---|---|
| 6.0 SP5 with the Processor Pack (issue #303) | 6.0 | 48% |
| 2012 | 2010 SP1 | 2% |
| 2013 | 2010 SP1 | 2% |
| 2015 Update 3, 32-bit; 64-bit | 2017 (14.16) | 50%; 44% |
| 2017 15.3 to 15.7 (14.11 to 14.14) | 14.16 | 53-73% |
| 2019 (14.29), 32-bit; 64-bit | 14.16 | 70%; 74% |

## The compilers

All from GitHub, pinned by commit and sha256, as the packs' others are. Every program and DLL of theirs that was checked carries a valid Microsoft signature.

| `into` | Rich header | `url` | Bytes | sha256 |
|---|---|---|---|---|
| `6.0SP5PP` | 6.0, 9044 | https://github.com/OmniBlade/decomp.me/releases/download/msvcwin9x/msvc6.5pp.tar.gz | 6,672,558 | `0de4c5dc848d59b8af842eb157ffe8b1d24fba6621b18be67ea9932e219ce14e` |
| `11.0` | 11.0, 50522 | https://github.com/archaic-msvc/msvc1100/archive/89087a636aea5e6f9450ee7e840ea71e08740ee1.tar.gz | 462,924,205 | `b1a422ef7f9d3576bf00fde301b5000b062a84acc4ff40e45bffba6e24431a9f` |
| `12.0` | 12.0, 40629 | https://github.com/ojdkbuild/tools_toolchain_vs2013e/archive/a6cea36c2e52a571864986ee2957fbd91d6f4ce8.tar.gz | 231,930,131 | `9f6140a53c5ab5f9a7fb13a973c92f62f91629e514962262b0d99f2398578eda` |
| `14.0`, `14.0-x64` | 14.0, 24245 | https://github.com/RapidCpp/toolchain/archive/ae4cb05c55ceceb7289bc28718ad22e2a8b6c474.tar.gz | 784,362,640 | `f049bbfaa2034a773911de31c7eb896b9f26e5a69a00994a49c658113a2a62bd` |
| `14.12` | 14.1, 25831 | https://github.com/ojdkbuild/tools_toolchain_vs2017bt/archive/ee20a12c95b6a8b5942bf66a48424f61d560e938.tar.gz | 156,876,368 | `c62017f6e5d45c1bdffbdcbf8850930736d01efdfaf1b841a0c8040394f739fd` |
| `14.29`, `14.29-x64` | 14.2, 30133 | https://github.com/ojdkbuild/tools_toolchain_vs2019bt_16113/archive/8739e474753c93215ecade7c36bb0f96b7f3903b.tar.gz | 889,923,746 | `9cb7db80fcce6344c2903e38e99fb56f1f6331ec514fef900e75c49777457bdf` |

Why these:

- **2012** is the release candidate, from an owner whose 2008 and 2010 the packs already use. It makes the same code as the finished 2012 for 99.6% of the functions of
  32 bytes or more, and the first release and Update 4 make the same as each other. No plain archive of a finished 2012 was found: `warren-bank/gyp_msvs_version_2012e` has the first release
  in a .7z, which the installer can't open, and Update 4 is only in Microsoft's ISO. Say in the docs that it's a release candidate.
- **2015** is Update 3. `SincoMao/AptioVBuildEnv`, which docs/VISUAL-CPP.md names, has it too but is about 1.8 GB. RapidCpp is one person's repo, so it was compared with Microsoft's own 2015: the same
  code for every function, and the same headers but for the version number in `crtversion.h`.
- **14.12** stands for 15.3 to 15.7: 72% as 14.11, 99% as 14.13, 90% as 14.14, each better than 14.16. 14.15 is the same as 14.16.
- **2022 and 2026 are left out, for a later PR** (the user's decision). No repo of either was found. When there is one, add 14.30 (November 2021), 14.40 (May 2024) and
  2026's 14.50 (November 2025) together. The user's own copy (the `visualcpp` kit) builds those games until then.

`keep` for each is in `prototype.diff`. In short: `Bin` and `Include` as today; for the x64 ones the compiler hosted on 32-bit, with `mspdb140.dll`, `mspdbcore.dll` and
`msobj140.dll` beside it as 14.16-x64 has; for 2012 also `VC/redist/x86/Microsoft.VC110.CRT` into `Bin` (Windows needs it). 2012's and 2013's `Bin` bring other processors' compilers along
(`amd64`, `x86_arm`), 2015's too: leave them out if `keep` can. 2015's 32-bit folder is 145 MB with them, 42 MB without.

## What to do

1. **`toolchains.toml`.** The Processor Pack joins `msvc` and runs through wibo. The others are `wine = true`: wibo's main stops at the first missing function in each.
   A new `winsdk-8.1`, from 2013's archive (`8.1/include/shared` and `um`), for 2012 and 2013; `winsdk-10.0.17763` for the rest.
2. **Group them as the packs already are: by era, named after the first version.** The user decided this; don't split them.
   - `msvc`: 6.0 to 7.1, and the Processor Pack.
   - `msvc2012`, new: 2012 and 2013. They can't join `msvc2005`, whose compilers run through wibo: `wine` is a whole pack's setting.
   - `msvc2015`: 2015, 2017 and 2019, as its comment planned. **Its id stays**: projects have it in their builds. Its name becomes
     "Microsoft Visual C++ 2015, 2017 and 2019 (PC)".
   So Compilers & tools gets one more tile, not seven. Put `msvc2012` between `msvc2005` and `msvc2015` in the file: the page shows them in that order.
   The cost, for `PR.md`: `msvc2015` goes from 235 MB to 2.1 GB to download (434 MB installed), and those who have it are asked to install it again
   (`toolchains.changed`). The archives stay in `.downloads`. Say the sizes in `packs` and home.js.
3. **The nearest build by number is sometimes the wrong compiler** (`Build.pack_version`, scratch.py:500). These builds need another rule:
   - 6.0's SP3, SP4, SP5 and SP6 (8447, 8799, 8966, 9782) → `6.0`. They make 6.0's code (99.9%). Without this, SP4, SP5 and SP6 games go to the Processor Pack, whose number is nearer, and
     about half of their functions come out different.
   - A 6.0 game that names no build, only its linker's version → `6.0`. `pack_version` takes the newest build then, which would be the Processor Pack. A 5.0 game's stand-in (`_nearest`,
     scratch.py:618) has the same problem.
   - 14.14's (from 26428) → `14.12` (90%, against 73% for 14.16). By number, builds from 26430 go to 14.16; 26428 itself is just nearer 14.12.
     So the rule needs a range of builds, not single ones.
   - 14.15's (from 26726) → `14.16` (100%). The nearest number gives this too.
   - 2019's first updates: 14.20 to 14.24 are nearer 14.16 in code (90-85%) than 14.29 (74-77%). They're another version ("14.2"), so they'd take 14.29. Decide, and say which.

   **Don't add these builds to `RICH_BUILDS`: that table means "the packs have this very build".** Tried on `6f7a332`: with SP5 or 14.14 in it, `exact` is true for a build the packs don't have,
   and `own_copy` (scratch.py:624) ignores the user's own copy of that very build. For 14.14 that means 90% instead of 100%. Put in `RICH_BUILDS` only the builds the packs have, and the rules
   above in a small table of their own, which `pack_version` reads after `self.own`. Tried too, with the 6.0 and 5.0 cases, 26428 and 26726: each then gets the compiler named above, `exact` stays false, and
   the user's own copy still wins.

   `own_copy` also picks by the nearest number, so a user whose only 6.0 copy is the Processor Pack gets it for an SP5 game, when the pack's 6.0 is much closer. It does so today. Fix it here:
   the Processor Pack, the user's copy or the pack's, builds only 9044 games unless the user chooses it.

   Then check the import's words for all of these builds: "much of it can match" (scratch.py:3674, where `exact` is false) undersells 6.0 for an SP5 game.
4. **`pack_x64`** (`WindowsPC.describe`) sends every 64-bit game to one pack: it has to follow the game's version, as `pack_by_version` does. home.js uses it (:404).
5. **The rest:** `MSVC_VERSIONS`, `packs` (`consoles/pc/__init__.py:56-90`), `MSVC_PACKS`, `RICH_BUILDS_X64` (scratch.py:99-108), `CW_PACK` (home.js:235). `MSVC_NAMES` is gone: `pack_name`
   (`kits/visualcpp.py:164`) makes the names from the ids. Tried with the new ids:
   - `14.12`, `14.29` and `14.29-x64` stop it with a `KeyError`, and `consoles/pc/__init__.py` calls it when it's loaded. Add 14.12 → 14.1 and 14.29 → 14.2 to `PACK_VERSIONS` (:161).
   - `6.0SP5PP` becomes "Visual C++ 6.0 SP5PP". It should say "Visual C++ 6.0 SP5 Processor Pack", as `RELEASES` does for a game's compiler.
   - `clflags.version_key` takes every new id, and reads `6.0SP5PP` as 6.0. Check that the Processor Pack's `cl.exe` takes the same flags.

   Then the words:
   docs/VISUAL-CPP.md, docs/GUIDE.md, ROADMAP.md ("Newer Windows games"), `consoles/pc/guides/x86.md`.
   docs/VISUAL-CPP.md already has the measurements and the sources, from PR #450. Here it needs the new rows in "The builds decompdecomp has" (say that 2012 is a release candidate),
   steps 3 and 4 of "Why the build matters", and "Builds that would help next" cut down to 2022 and 2026.
6. **Tile names** (Compilers & tools). A title is one line when it's no wider than "Microsoft Visual C++ 2005, 2008 and 2010 (PC)", 323 pixels in the app:
   - `msvc`: "Microsoft Visual C++ 6.0, 6.0 PP, 7.0 and 7.1" (297). Without "(PC)": the tile has a PC label, and with it the title is 331. "PP" is explained in the grey text below,
     which wraps anyway: "Visual C++ 6.0, 6.0 SP5 with the Processor Pack (PP), 7.0 and 7.1, ...".
   - PR #436, merged, gave these tiles longer names ("Microsoft Visual C++ 6.0, .NET 2002 (7.0) and .NET 2003 (7.1) for PC"). Follow its way of naming, not the title above, and put the Processor
     Pack only in the grey text.
7. **The user's own copy** (`kits/visualcpp.py:183`): "any version from 2.0 to 2022" becomes "2.0 to 2026". The kit already names 2026 (14.50).
8. Not blocked: PRs #436 (`814c347`) and #450 (`a347c19`), which change the same files, merged on 2026-12-24. Start from `main`.
   PR #506, open on 2026-12-31, changes `consoles/pc/scratch.py`, `consoles/pc/__init__.py` and `tests/test_pc.py` too: whichever merges second may need a rebase.

## Known limits, for `PR.md`

- 2015's first release and Updates 1 and 2 build with Update 3, whose optimizer was new. How alike they are isn't known.
- 64-bit 2019 games: `funclets_x64` doesn't read their exception data (`__CxxFrameHandler4`; ROADMAP.md, item F).
- 64-bit 2012 and 2013 games still build with 2017's.
- Not tried on Windows or Linux, nor on a real game.

## Tests

- Without the packs: each version's builds take the compiler named above, on 32 and 64 bits; the cases of step 3 each have a test, with and without a copy of the user's own. `tests/test_pc.py`
  (:1927-2062) asserts today's stand-ins: change them. `test_every_visual_cpp_the_import_picks_is_in_a_compiler_pack` (:2051) expects each compiler once in `RICH_BUILDS`, another reason for
  step 3's separate table. `test_a_pack_compiler_is_named_by_its_product_and_version` (:6632) lists every name: add the new ones.
- With the packs (skips without): one test over the versions, as `test_a_game_of_2017_imports_with_its_own_visual_cpp_and_all_of_it_matches` (:1762) and the 64-bit one (:1822) do.
  `scripts/test_proto.py` and `test_proto64.py` are sketches.
- The relevant tests: `tests/test_pc.py tests/test_pc_clflags.py tests/test_toolchains.py tests/test_wine.py tests/test_kits.py tests/test_gui.py`. test_pc_clflags.py runs its boundaries on every
  installed version.
- Use a toolchain folder of your own (`$DECOMPNET_TOOLCHAINS`), never the user's.

`PR.md` says "part of #303", not "Fixes": it asks for every compiler decomp.me has. Once the Processor Pack is merged, the user can close #303 by hand, with a comment: `msvc6.5pp` is in; 6.3, 6.4,
6.5 and 6.6 aren't, because they make 6.0's code (99.9%); for another compiler, open an issue that names the game.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
