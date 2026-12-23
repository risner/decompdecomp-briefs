# Fix 14: a game of before 2015 that takes its C runtime from a DLL builds with /MD

Severity: medium. Read 00-README.md first for setup, tests and the deliverables. Line numbers are at `33510fe` (main on 2026-12-23). From study 41
(`~/tmp/decomp-PC/prs/41-visual-cpp-2012-to-2022-phase-d/`): its write-up has the measurements.
Branch: `fix/c-runtime-dll-before-2015`.

## The problem

A program that imports `msvcrt.dll`, `msvcr71.dll`, `msvcr90.dll` and the like was built with `/MD`: it calls the C runtime through its
imports, `call [__imp__strncpy]`, 6 bytes. Its project builds without `/MD`, which gives `call _strncpy`, 5 bytes. So no function that calls
the C runtime can match unless an agent finds the flag. `builds_md` (scratch.py:3096) says yes only from 2015 on (`DLL_RUNTIME_FROM`, :136).

Tried: all nine older compilers of the packs take `/MD` with the headers they have, and call through `__imp__`. In 7.1 and 2010 SP1, 12% of the
functions of 32 bytes or more of some open-source code change with it.

## What to do

1. `builds_md`: every version, so `DLL_RUNTIME_FROM` can go. An own copy of 2.0 to 5.0 too? Not tried: find out or leave them out.
2. `configure_settings` (:3064) puts `/MD` in by replacing the text `"/EHsc"]  # /EHsc`. **For 6.0 to 7.1 the text is `/GX`, so nothing is
   replaced, while the log says it builds with `/MD`.** Handle both.
3. **Is importing one of those DLLs enough proof?** `C_RUNTIME_DLL` (scratch.py:134) also takes `msvcrt.dll`, a part of Windows. A program with its own C
   runtime can import from it, or from another version's, through a library. Look at the user's own older games, read only. If it happens, ask for a DLL
   that fits the compiler (`msvcrt` for 6.0, `msvcr70`, `msvcr71`, `msvcr80`...).
4. Projects made before: `KEPT_SETTINGS` keeps their `CL_FLAGS`, and a match made without `/MD` could break with it. Leave them; the
   feed or `PR.md` can say that Settings or `search_flags` adds it.

Text that says "not yet": ROADMAP.md:811-815, the comments and docstrings around `builds_md`, and docs/GUIDE.md if it does.

## Tests

- `test_a_projects_flags_follow_its_compiler_and_how_it_takes_its_c_runtime` and
  `test_builds_md_reads_a_copy_whose_id_names_its_revision` (tests/test_pc.py:2685, :6352) assert today's behaviour: both failed when the limit was moved.
- For 6.0, 7.1, 9.0 and 10.0SP1, by hand and with the user's copies: the flags in configure.py, and what the log says, agree.
- With the packs: a file with a C runtime call, built by a project's own rule, has `__imp__` in its object, and matches a call through the import table.

## Not in this PR

A DLL of the game's built the other way than its program. ROADMAP.md says it needs flags that a file keeps through `split_file`; since
PR #346 and PR #404 it has them. The import could write `/MD` or `/MT` for that DLL's files with `set_file_flags` (scratch.py:2915), where it now only
logs the difference (:3088). cl.exe warns when `/MT` follows `/MD` (D9025): see that nothing takes it for an error. Do it when a game needs it, and
correct ROADMAP.md's reason in this PR.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
