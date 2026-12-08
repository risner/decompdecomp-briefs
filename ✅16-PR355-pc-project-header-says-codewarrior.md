# Fix 16: a PC project's header calls its compiler "CodeWarrior MSVC/14.16"

Severity: low (wording, but wrong). Written so it can be posted as an issue as it is; small enough for a PR right
after. Read 00-README.md for setup and the deliverable if it becomes a PR.

## What the user sees

A PC game started from scratch with Visual C++ 2017 shows this chip in its project header:

```
CodeWarrior MSVC/14.16
```

CodeWarrior is Metrowerks' compiler for GameCube, Wii and DS games. The project is built with Visual C++ 2017
(`MSVC/14.16`), as its Settings panel says. The same happens for every project started from scratch or forked that
isn't a GameCube, Wii or DS one: a PC game ("CodeWarrior MSVC/6.0"), an Xbox game ("CodeWarrior MSVC/7.1"), a PS4
game ("CodeWarrior clang-5.0.2"), and a PC game built with a Visual C++ copy of the user's own ("CodeWarrior
MSVC/own-19.16.27027").

## Why

Projects started from scratch were GameCube, Wii and DS ones when the header was written; all of their compilers
are CodeWarriors, so the GUI put the word in front of the compiler id itself.

## Files (lines at main db5a81c)

- `src/decompnet/app/static/js/project.js:227`, `renderHeader`:
  `const comp = fork ? (ov.compiler_name ? cwName(ov.compiler_name) : "") : ov.compiler.name;`
- `src/decompnet/app/static/js/steering.js:303`: `cwName` adds "CodeWarrior for DS " to a `DS/` id and
  "CodeWarrior " to anything else. `renderHeader` is its only caller.
- `src/decompnet/app/forkengine.py`, `overview` (:4181): both of its answers (:4191 for a project whose folder is
  missing, :4214 otherwise) send `"compiler_name": cfg.get("compiler")`, the compiler's id, not its name.
  `_compiler_facts` (:4272) also sends `compiler.name` for a project whose console gives each file a compiler,
  from `consoles.compiler_name(own)`.
- `src/decompnet/consoles/__init__.py:737`, `compiler_name`: a compiler's name from the console that lists it.
  Each console already has the right ones: GameCube and Wii "CodeWarrior GC/1.3.2" (`gc_wii/__init__.py:45`,
  `:190`), DS "CodeWarrior for DS 2.0" (`nds/__init__.py:38`), PC "Visual C++ 14.16 (2017)" (`pc/__init__.py:56`,
  `:72`), Xbox "Visual C++ 7.1" (`xbox/__init__.py:47`), PS4 "Clang 5.0.2 (Orbis era)" (`ps4/__init__.py:31`), a
  copy of the user's own its kit's name (`pc/__init__.py:167`).

## How to reproduce

Start any PC game from scratch (the repo's demo game, `projects/demo-pc`, is enough), open the project: the
header's compiler chip reads "CodeWarrior MSVC/6.0". Then open Settings: it says Visual C++ 6.0.

## What the fix should do

- The server names the compiler, as it does everywhere else: `overview` sends the console's name for it
  (`consoles.compiler_name(cfg["compiler"])` when the project has one) beside the id, in both of its answers.
- `renderHeader` shows that name; `cwName` goes (it has no other caller), so no compiler is named in the GUI's
  script.
- GameCube, Wii and DS projects keep exactly what they show today ("CodeWarrior GC/1.3.2", "CodeWarrior for DS
  2.0"), because their consoles' names are those.
- Check whether the header should rather show the compiler the project uses now (`_compiler_facts`'s
  `compiler.name`, which follows the project's configured compiler) than the one it was imported with
  (`cfg["compiler"]`): they differ once a user changes the project's compiler in Settings.

## Tests to add

- `tests/test_pc.py` (or the forks tests): a PC project's `overview` names its compiler "Visual C++ ..." and not
  CodeWarrior; a GameCube project's still "CodeWarrior ...".
- The GUI's scripts are tested in node (`tests/test_gui.py` runs `tests/gui_*.js`, which load the page's scripts
  into a stand-in page; `tests/gui_compiler.js` shows how). A small test of `renderHeader` with a PC overview and a
  DS overview: the chip reads the name the overview gave.

## Related

- Brief 15 changes how a Visual C++ copy of the user's own is named ("your Visual C++ 2005 (14.0.50727.42)"). With
  this fix the header shows that name too, so whichever lands second should check the header with an own copy.
