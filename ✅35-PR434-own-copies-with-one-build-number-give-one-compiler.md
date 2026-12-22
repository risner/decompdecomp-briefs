# Fix 35: two Visual C++ copies of the user's own that differ only in their revision (2005's RTM and SP1) give one compiler id, so the second is never offered

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at `20c2b67` (main
on 2026-12-07). Brief 15 (PR #380) and brief 19 (PR #419) have merged since and changed the same module, and the id is
still made from three numbers. Found while testing brief 15.

**Status: done.** PR #434 was approved by n-delic and merged on 2026-12-22 as `745d0d4`. The review's note on
CONTRIBUTING.md is in PR #439; its other two describe what the PR does on purpose. The rest of this brief is as it
stood before the merge.

## The problem

- A copy's compiler id is the first three numbers of its c2.dll's file version: `short = ".".join(build.split(".")[:3])`
  gives `own-14.0.50727` (`src/decompnet/kits/visualcpp.py`, `compilers` :121-141; `short` at :135, the id at :138).
  The fourth number, the revision, is left out. Visual C++ 2005's RTM is 14.0.50727.42 and its SP1 is
  14.0.50727.762 (the two 2005 archives of the `msvc2005` pack, `toolchains.toml:1072` and :1078), so both give
  `own-14.0.50727`, and their 64-bit compilers both give `own-14.0.50727-x64`.
- `kits.compilers` (`src/decompnet/kits/__init__.py:156-170`) keeps one compiler per id: `out.setdefault(c.version,
  c)` at :168, "Two copies of one build give one compiler (the first copy's)". That is right for one build set up
  twice. For two builds under one id it drops the copy recorded second, and nothing says so.
- The kit's contract says otherwise: `OwnCompiler.version` is "what a project's build calls it, unique per copy"
  (`kits/__init__.py:37`), and CONTRIBUTING.md:280-282 repeats that a kit's `version` name "must be unique per
  copy".

## What happens

Made on main with `make_vc` (`tests/test_kits.py:62`), two copies, each with `VC/bin` and `VC/bin/x86_amd64`, set
up in Setup in this order:

| | 2005 RTM (14.0.50727.42), set up first | 2005 SP1 (14.0.50727.762), set up second |
|---|---|---|
| Setup's card (`src/decompnet/app/static/js/pages.js:176-177`) | ✓ 14.0.50727.42, "Visual C++ 14.0.50727.42" | ✓ 14.0.50727.762, "Visual C++ 14.0.50727.762" |
| `kits.compilers(("visualcpp",))` | `own-14.0.50727` (rtm/VC/bin/cl.exe), `own-14.0.50727-x64` | nothing |
| The PC console's compilers (`consoles/pc/__init__.py:169-174`) | `MSVC/own-14.0.50727`, `MSVC/own-14.0.50727-x64` | nothing |
| What configure.py is given (`scratch.own_compiler_args` :2767-2770) | both | nothing |

- The second copy's compilers are in no list: not in Settings' choice for a file or a project, not in
  try_compiler's, and not among the import's candidates (`scratch.own_copy` :603-617 picks from `kits.compilers`).
- The other way round (SP1 first) is the same with RTM dropped. The copy recorded first is the one offered.
- Remove the first copy (`toolchains.remove_local` :549-560) and the second takes its ids: `own-14.0.50727` then
  names SP1's cl.exe. A project whose file built with that id under RTM builds it with SP1 from then on, with no
  word.
- One build set up twice (two folders, one file version) gives one compiler per target. That is meant, and should
  stay so.

Why it's low: the one pair known is 2005's, and the pack has both builds for 32-bit programs (`MSVC/8.0` and
`MSVC/8.0SP1`), so nobody needs own copies of the two for a 32-bit game. Own 2005 copies are wanted for 64-bit
ones, which the packs have no 2005 compiler for (#278, #281), and there both x64 compilers collide the same way.
Whether another release differs from the next only in the revision (an update that kept the build number) isn't
known here; the fix shouldn't depend on which pairs exist.

With brief 15 merged it shows more: Setup lists "your Visual C++ 2005 SP1 (14.0.50727.762)" with a ✓, and Settings
offers only "your Visual C++ 2005 (14.0.50727.42)".

## Files

- `src/decompnet/kits/visualcpp.py`: `compilers` (:121-141; `short` :135, the id :138), `verify` (:158-187).
  `other_toolsets` (:143-156) reads the copies Setup recorded (`folders(self.id)`, :150) to say what lies beside a
  copy: the one place a kit part looks at other copies today.
- `src/decompnet/kits/__init__.py`: `OwnCompiler.version` (:37; `build` :42), `compilers` (:156-170; one per id at
  :168), `own_compiler` (:172-176).
- `src/decompnet/toolchains.py`: `_copies` (:494-498), `local_folders` (:501-511; the recorded order),
  `_link_local` (:521-537; a new copy is appended at :535), `remove_local` (:549-560), `_local_status`
  (:1026-1039; what the card shows).
- `src/decompnet/consoles/pc/__init__.py`: `kit_compilers` (:169-174) makes `MSVC/<id>` of each.
- `src/decompnet/consoles/pc/scratch.py`: `own_copy` (:603-617), `set_own_compiler` (:2555-2568; writes the id
  into configure.py's `MSVC_VERSION` and the manifest), `builds_md` (:2687-2695; :2691 is
  `re.fullmatch(r"own-(\d+\.\d+\.\d+)(?:-x64)?", ...)`: an id with a fourth number wouldn't match, and the file
  would be taken not to build with /MD), `tool_args` (:2750-2764), `own_compiler_args` (:2767-2770),
  `own_versions` (:2773-2775).
- `src/decompnet/consoles/pc/clflags.py`: `version_key` (:39; :43 is `re.match(r"own-(\d+)\.(\d+)\.(\d+)", ...)`, a
  prefix match, so a longer id still reads).
- `src/decompnet/consoles/pc/project_template/tools/configure.py`: `--own` (:44-46), `OWN` (:59: by name), `msvc`
  (:79-97: a name no `--own` gave ends in "configure: Visual C++ <name> isn't in ..." at :88-89), `runner`
  (:105-113; the copy's at :111-113).
- `CONTRIBUTING.md:279-282`: "Nothing in a part may assume one copy: `compilers(folder)` reads that copy only, and
  its `version` name must be unique per copy".
- Tests: `tests/test_kits.py`: `make_vc` (:62), `_setup` (:106),
  `test_a_kit_has_several_copies_each_checked_listed_and_removable` (:110; the XDK's, one compiler per build),
  `test_visual_cpp_is_recognised_in_its_layouts_and_run_by_the_right_runner` (:159; a stand-in, no scratch
  toolchains folder), `test_one_registered_copy_keeps_both_targets_and_reads_their_own_builds` (:570),
  `test_kits_compilers_skips_an_unreadable_copy_and_keeps_the_rest` (:638; `kits.folders` monkeypatched).
  `tests/test_pc.py`: `_registered` (:3492), `_own_copies` (:4431),
  `test_a_game_of_a_build_no_pack_has_builds_with_the_users_own_visual_cpp` (:4439),
  `test_configure_names_each_of_two_own_copies_compilers_in_the_ninja_build` (:4471),
  `test_a_projects_flags_follow_its_compiler_and_how_it_takes_its_c_runtime` (:2533; `builds_md` at :2560-2561),
  `test_own_compiler_selection_never_crosses_targets` (:5036). `tests/test_pc_clflags.py:45-47`: `version_key`.

## What the fix should do

Three wants pull against each other:

1. Two registered copies that are different builds give two compilers.
2. An id a project has stored (`.decomp.wtf.json`'s `compiler`, `config/<version>/file_compilers.json`, configure.py's
   `MSVC_VERSION`) goes on naming the copy it named: a copy added later never takes it.
3. The id's shape is read in two places (`builds_md` :2691, `version_key` clflags.py:43) and is a key of
   configure.py's `OWN` (:59), which takes any name.

For the issue to settle:

- **Recommended: three numbers as today, and the fourth for a copy that would share them.** When a copy's build
  differs from an earlier copy's under the same three numbers, its ids are `own-<whole file version>` and
  `own-<whole file version>-x64` (`own-14.0.50727.762`, `own-14.0.50727.762-x64`). No id changes for anyone
  without such a pair, a copy added later never takes an earlier one's id, and `kits.compilers` needs no change, as
  the ids differ. `builds_md`'s pattern takes a fourth number. Known limit, to accept or not: remove the copy that
  holds the three-number id, and the other takes it, as today. A project that stored the four-number id then stops
  at configure.py's "isn't in ..." (:88-89), which says what's missing, where today it would change compiler
  without a word.
- **How the kit learns that an id is taken.** Two ways, and the first keeps CONTRIBUTING.md:280 true:
  - The connector tells it: `kits.compilers` passes each kit's `compilers()` the ids the copies before it gave,
    each with its build (a keyword with a default, so XDK's, PS3's and the own-compiler kits' `compilers` only
    gain the parameter). `compilers(folder)` still reads its copy alone, and a stand-in called in a test behaves
    the same whatever the developer has in their own Setup.
  - Or the kit reads `folders(self.id)` itself, as `other_toolsets` does (:150). Then `compilers(folder)` depends
    on Setup's records, CONTRIBUTING.md:280 is no longer true as written, and a stand-in's `compilers()` in a test
    outside a scratch toolchains folder (as :159 is) would depend on what the developer registered: every such
    test gets `_setup` (:106).
- **All four numbers always** (`own-15.0.30729.1`): the simplest rule, and stable. It changes every own-copy id, so
  every project made before stops at configure.py's message until its compiler is chosen again, unless a
  three-number id is resolved to the one registered copy whose build starts with it (ambiguous with this pair
  registered: say which is taken). More to do and more to get wrong, for a rare pair.
- **Three numbers, and the fourth when it's neither 0 nor 1.** 2005's are 42 and 762, so it separates this pair and
  changes no other known id. It rests on a guess, that two compilers differing only in a revision of 0 and 1 make
  the same code. Not this, unless that's known to hold.
- **If the ids are to stay as they are:** `verify` (:158-187) should at least say of the second copy that it gives
  the id of another and won't be offered. With any of the above nothing is dropped, so there is nothing to say.
- `own_copy` (:603-617) needs no change: both copies are candidates then. A game that names only its linker's
  version takes "the newest copy of it" by build number, 50727 for both: the first registered. Say so, or leave it.

## Tests to add

In `tests/test_kits.py`, with `_setup` (:106) and `make_vc`:

- A 2005 RTM copy, then a 2005 SP1 copy, each with `VC/bin` and `VC/bin/x86_amd64`: `kits.compilers(("visualcpp",))`
  gives four, the first copy's under today's ids and the second's under four-number ones; each `exe` is in its own
  copy; the PC console's `compilers` lists the four ids; `own_compiler_args` (:2767) names all four.
- The other order: SP1 has the three-number ids and RTM the four-number ones.
- One copy of each by itself: today's ids, three numbers.
- One build in two folders: one compiler per target, the first copy's (unchanged; the XDK's test at :110 is the
  model).
- `remove_local` of the first copy: the second's ids are the three-number ones again, or stay four if the fix
  keeps them.
- A stand-in `compilers(copy)` gives today's ids whatever the developer's Setup holds (with the connector telling
  the kit: nothing to add; with the kit reading `folders`: the stand-in tests outside a scratch toolchains folder,
  as :159, get `_setup`).

In `tests/test_pc.py`:

- `builds_md` for a four-number id, with and without `-x64` (:2560 is the pattern).
- `clflags.version_key("own-14.0.50727.762")` is `(8, 0, 0)` (`tests/test_pc_clflags.py:45-47`).
- A project whose file builds with `MSVC/own-14.0.50727.762` configures and compiles with the second copy's
  cl.exe (`test_configure_names_each_of_two_own_copies_compilers_in_the_ninja_build`, :4471, is the model).
- `set_own_compiler` (:2555) with a four-number id writes it whole.
- A project made with the three-number id before the second copy was added configures the same after it.
- Use `_own_copies` (:4431) for copies in a test with no registered project. Not beside `_registered` (:3492):
  a registered project's indexer thread measures with objdiff from the toolchains folder, and a scratch one holds
  none.

## Related

- Brief 15 (`prs/15-own-visual-cpp-names-by-product/`) names a copy by its product in the same method, and keeps
  the ids. It adds 52 lines to the kit module above the class, so apply its diff first or move these lines after it.
  Its names make this gap show: the dropped copy is the one Setup calls "Visual C++ 2005 SP1".
- Brief 19 is the other way a copy hides one beside it (a compiler folder with no version).
- #356 added `other_toolsets` (:143-156), the first kit part to read `folders(self.id)`.
- #278 and #281: why a user has own 2005 copies (the packs have no 64-bit 2005 compiler).
- The XDK kit has no such pair: its id is its build (`xdk-3911`).
