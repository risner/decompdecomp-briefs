# Fix 31: Compilers & tools and the compiler menus list each console's compilers together, oldest first

Severity: low. Read 00-README.md first for setup, tests and the deliverables. Line numbers are at `33510fe` (main on 2026-12-23). Branch:
`fix/compilers-and-tools-in-order`. It needs no other brief. `tile-order.diff`, in the folder of study 41
(`~/tmp/decomp-PC/prs/41-visual-cpp-2012-to-2022-phase-d/`), does steps 1 and 2, and was tried in the app.

**2026-12-28:** the change for issue #480 (PR #489), prepared by the user, adds `ee-gcc-2.95.3-114` to `toolchains.toml` where `tile-order.diff` moves `ee-gcc-2.96`, and the two conflict there. Do this
after it. Then the PS2's order is 2.9, 2.95.2, 2.95.3 (114), 2.95.3 (136), 2.96.

## The problem

Compilers & tools shows its tiles in the order of `toolchains.toml`, then the user's own copies. So with "All" chosen:

- the N64's GCC comes first and its two IDO compilers after all the PSP's;
- tools stand among the compilers, and Clang (PS4) after them;
- each console's "your own copy" is at the end, far from the console's other compilers;
- some are out of order: IDO 7.1 before 5.3, the PS2's GCC 2.96 before 2.9 and 2.95, the PlayStation's GCC 2.7.2 CDK (PSY-Q 4.1) before 2.7.2 (4.0).

The compiler menu (the import's and a ROM project's settings, `fillCompilers`, home.js:502) has the same list, so the same order within a console.

## What to do

1. **`renderTools`** (`app/static/js/pages.js:159`): sort the tiles by their chip: each platform together in the chips' order, the tools last. `sort` is stable, so within a
   platform the file's order stays. The chips themselves don't change.
2. **`toolchains.toml`**: move whole entries, with the comments right above them. `ido-5.3` before `ido-7.1`; `ee-gcc-2.96` after `ee-gcc-2.95.3`; `gcc-2.7.2-psx` before
   `gcc-2.7.2-cdk-psx`. This puts the menu in order too. Nothing inside an entry changes, so no install is out of date (`toolchains.changed` goes by the entry).
3. A line at the top of `toolchains.toml`, and in CONTRIBUTING.md ("Adding a compiler to a console"): a console's compilers go oldest first.

**Don't reorder the consoles' own lists** (`compilers = (...)` in `consoles/*/__init__.py`). There the first is the import's default (consoles/__init__.py:91): the PS2's 2.96 is first on
purpose. The menu is told which to select, so it still selects 2.96 with 2.9 above it.

## Tests

- `renderTools`, in a JavaScript test as `tests/gui_linuxvm.js`: tiles of two platforms and a tool, mixed, come out grouped, the tools last. With a chip chosen, only that platform's.
- `toolchains.toml`: within each platform, IDO, EE-GCC and the PlayStation's GCC are in the order above. The test should name the pairs, not sort by number: "2.9-991111" isn't
  older than "2.96" to every way of comparing.
- The menu for the PS2 still selects `ee-gcc-2.96`, for the N64 `gcc-2.7.2-kmc`, for the PSP `psp-gcc-1.7.1`.
- The relevant tests: `tests/test_toolchains.py tests/test_consoles.py tests/test_gui.py`.
  On the user's Mac four GameCube tests in test_consoles.py (`[gc]`) end in errors on main as well: "the first build failed". They aren't this change's.

## With brief 13

Brief 13 adds `msvc2012` to `toolchains.toml`. It goes between `msvc2005` and `msvc2015` either way. The two PRs touch other lines of the file, so either can go first.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
