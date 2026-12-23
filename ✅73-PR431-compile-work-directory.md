# Fix 73: compiles work in a folder you choose, and headers are cached once instead of copied every time

Severity: high. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0`
(upstream/main on 2026-12-15, with #398, #399 and #401 merged). This is split out of brief 21 (draft PR #357) and
makes a smaller first piece of its SSD work: a compile work directory the user picks (a RAM disk, later), plus a cached
include/context directory so a compile doesn't copy the project's headers and `context.h` every time.
Part of issue #440.

Branch: `perf/compile-work-directory`. It covers only ROM-mode compiles that run directly on the host, with sandbox
mode `none` or `bwrap` (the native and wibo compilers on Linux, macOS and Windows). WSL compiles (the PS2 report),
the macOS Linux runner and PROJECT/fork-mode builds are not in this PR; see "Not in this PR".

## What was built instead (2026-12-22)

PR #431 is right where this brief differs from it. PR.md has the details.

- **Default folder:** `/dev/shm` on Linux, else the app's own `.decomp/tmp`, emptied at start. Never the system's temp
  folder while the app runs, as macOS deletes files over 3 days old from it, in use or not. Backups aren't excluded.
- **Header cache:** one per app process. It keeps what a compile is reading and the 8 used last. A lock file shows
  whether its app still runs. An entry with a file missing is built again.
- **Headers** are read before a folder is chosen, so a project's error is never blamed on the compile folder.
- **`include/`** is a link to the cache (a junction on Windows), or a read-only mount in bwrap.
- **Measured:** 3,000 compiles with a real 21 KB header wrote 136 MB on main and 101 MB with the PR. Most of the rest is
  each compile's own work folder, which only a RAM disk keeps off the SSD.
- **Not covered:** WSL, the macOS Linux runner, and project-mode builds (brief 87).

## Why

Brief 21: users saw their SSDs wear down, because a Deep permuter search compiles every variant it tries and writes to
the disk each time (one Mac Studio wrote 36.9 TB in a week). In ROM mode every compile makes a temporary work folder on
the system disk with:

- `func.c` (or `func.cpp`), the prelude, `#include "context.h"` and the submitted source - a few KB, new each try;
- `func.o`, the object - a few KB, new each try;
- `include/`, a **copy of every project include directory** plus `context.h` from the database - often megabytes,
  copied and CRLF-normalized again on every single compile.

The source and object really are per-compile, but the include directory and `context.h` are not: the include dirs are
static files in the project folder, and `context.h` only changes when someone edits the shared header (a new
`context_versions` row). The big per-compile write can go away by caching one merged include directory per header
version and having the compiler read it in place.

### Why a cached directory, not links or pipes

- **Hard links** only work within one filesystem. A project on the SSD and a compile folder on a RAM disk are always
  different filesystems, so linking a header into the work folder fails with `EXDEV`; if both are on the SSD, linking
  still writes metadata per compile and gains less.
- **Symlinks** cross filesystems, but on Windows creating file symlinks needs administrator rights or Developer Mode
  (directory junctions need neither, which is why `forks/memory.py` uses them, but a header is a file). A per-compile
  link is also still a write in the work folder.
- **Pipes / stdin** aren't portable: `compile_source` runs the ~40 command templates in `toolchains.toml`, including
  MSVC's `cl.exe` (which can't read C from stdin) and old GCC/CodeWarrior-style compilers; Windows has no `/dev/fd` or
  FIFOs as ordinary file paths; preprocessors reopen headers and expect seekable files. WSL is Linux, but the same
  command templates run there, so pipes would still break some compilers.
- **One cached directory** works everywhere: all toolchains take a single include directory through `{include}`
  (most as `-I{include}`, agbcc as a positional directory, and own kits as `-I{include}`). For an unsandboxed compiler
  it is an absolute path; for bwrap it is mounted read-only at `/work/include`.

## The problem (at a7b46a0)

`compiler.py`:

- `compile_source` (`src/decompnet/compiler.py:207-238`) makes `tempfile.TemporaryDirectory(prefix="decompnet-")`
  (`:217`) in the system temp folder, on the disk. It creates `work/include` (`:219`), copies each `cfg.include_dirs`
  into it (`:221-222`), rewrites every copied `.h`/`.hpp`/`.hxx`/`.inc`/`.inl` that has CRLF to LF (`:223-227`), and
  writes `context.h` (`:229`). That is the per-compile multi-MB write.
- `_compile_as` (`compiler.py:244-271`) writes `func.{ext}` (`:246`), substitutes `{src}`, `{obj}` and `{include}`
  (`:248-250`); `{include}` is `{root}/include`, where `_root` (`:104-107`) is `/work` for bwrap and the work path
  itself for `none`. `func.o` and any toolchain intermediates (`.s`, `.i`, `.m.s`) are written in `work`.
- `_wrap` (`compiler.py:110-131`): for bwrap, `cfg.ro_paths` are mounted read-only (`:128-129`) **before**
  `--bind work /work` (`:130`). A cache path added to `ro_paths` would be hidden by the work bind; it must be mounted
  after it.
- `_exec` (`compiler.py:135-174`) launches the compiler without an `env=` (`:150-152`). GCC without `-pipe` writes
  its assembly to the host's `TMPDIR`/`TEMP`, outside the work folder and still on the disk.
- `CompilerConfig.include_dirs` (`compiler.py:72-83`) is built by `project.compiler_config`
  (`src/decompnet/project.py:30-96`, `:90`) and `_own_config` (`project.py:110-116`); both are absolute project paths.
  `cfg.ro_paths` is at `project.py:39,66,89`.
- All toolchain commands use `{include}`: e.g. `toolchains.toml:72` (PSY-Q `-I{include}`), `:283` (EE-GCC), and
  `:975` (agbcc passes `{include}` as one positional directory argument). So `{include}` must stay one directory, not
  become several `-I` arguments.
- `seeds.run_m2c` (`src/decompnet/seeds.py:357-392`) makes `TemporaryDirectory(prefix="decompnet-m2c-")` (`:367`) in
  the system temp folder and writes `{name}.s`, optional `data.s` and a multi-MB `context.c` into it.

Settings:

- `Settings.public` (`src/decompnet/app/support.py:300-316`) has no compile directory; `api_settings`
  (`src/decompnet/app/routes/setup.py:292-326`) handles `rom_library` at `:323-324` only; `server.build` creates
  `Settings` at `src/decompnet/app/server.py:93` and never configures a compile folder.
- Settings UI: `index.html:516-530` has the Settings page (ROM library panel at `:522-526`); `pages.js`
  `showSettingsPage` (`:253-308`) fills and saves `rom_library` at `:297-304`, copying `/api/pick`'s folder-picker
  pattern (`kind: "folder"`).

`compiler.py` at `a7b46a0` has no logger (`import logging` / `log = logging.getLogger("decompdecomp")`), unlike
other modules that write to the app log.

## What the PR does

Keep it small. There are no new status endpoints, no `Require it`, no `WorkDirProblem`, no mount or free-space
checks, and no retry around a compiler that failed. If the chosen folder can't be used, say so once in the log and use
the system temp folder.

### 1. A compile folder in Settings and in `DECOMP_COMPILE_DIR`

In `src/decompnet/compiler.py`:

- Add `normalize_compile_dir(text) -> str`. Strip whitespace and then surrounding quotes **before** checking for an
  empty string (`hostenv.local_path('""')` is `.`, the app's own folder), then use `hostenv.local_path(cleaned)`
  (`src/decompnet/hostenv.py:71-80`), which expands `~` and handles Windows paths in WSL and `/mnt/c` paths on native
  Windows. Empty input returns `""`.
- Add a module-level configured folder (`configure_compile_dir(folder)` storing the normalized string, default `""`).
  At use, `DECOMP_COMPILE_DIR`, when set and non-empty after normalization, takes precedence over the saved setting.
  This is just the launch's choice; no requirement flag. Keep the configured value read/write thread-safe enough for
  concurrent compiles (a simple variable assignment in CPython is fine; a lock is optional).
- Add a helper that returns the usable chosen folder or `None`: empty/None means no chosen folder **(do not auto-pick
  `/dev/shm`)**; otherwise it must be absolute, an existing directory, and writable/executable (`os.access` with
  `W_OK | X_OK`). A relative, missing, non-directory, or unwritable folder is passed over. Log one warning per
  folder/problem (a small set cleared when the setting changes) and use `None`. Don't check free space, mount points,
  or prove a RAM disk.
- Do not add `WorkDirProblem` or any `Require it` behavior.

In the app:

- `Settings.public()` adds `"compile_dir": str(self.data.get("compile_dir") or "")`.
- `api_settings`: when `"compile_dir"` is in the body, set `settings.data["compile_dir"] =
  compiler.normalize_compile_dir(data["compile_dir"])` and call `compiler.configure_compile_dir(...)`, then save and
  return settings as the route already does. No `compile_dir_required` field.
- `server.build` (after `Settings` is loaded at `server.py:93`) calls
  `compiler.configure_compile_dir(settings.data.get("compile_dir", ""))` so a saved folder is used from startup.
- UI: add a "Compile folder" panel in Settings near ROM library (`index.html:522-527`), with a folder-path input
  (id `compileDir`), a "Choose folder…" button using the existing `/api/pick` folder picker (as `romLibraryPick`
  does at `pages.js:299-304`) and a Save button. In `showSettingsPage` (`pages.js:253-308`) fill the input from
  `st.settings.compile_dir || ""` and save with the existing `save({ compile_dir: ... }, "Compile folder saved.")`.
  Text: compiles put their temporary work files here (a RAM disk can be used); leave empty for the system temp
  folder. Do not add status, room, Check, Require it, or home-page notice UI.
- `docs/GUIDE.md`: one short paragraph under the relevant settings/work section explaining Settings → Compile folder
  and `DECOMP_COMPILE_DIR`, that the folder holds temporary compile files (safe to point at a RAM disk), and that
  leaving it empty uses the system temp folder. Say WSL and the macOS Linux runner aren't covered yet.

### 2. Work folder

In `compile_source` (`compiler.py:207-238`), only for `_sandbox_mode(cfg)` in `("none", "bwrap")`:

- Pick the parent: the usable chosen folder if any, else `None` (system temp). `_sandbox_mode` is `wsl` for
  `cfg.wsl`, `linux-vm` for `cfg.linux_vm` (do **not** use the chosen folder or the include cache for those; leave
  their current code path and behavior exactly as it is for now).
- Make the work folder with `tempfile.TemporaryDirectory(prefix="decompnet-", dir=parent)`. If creating or writing in
  the chosen folder raises `OSError` during our own setup (the folder vanished, filled, became read-only), log one
  warning and do the compile once in the system temp folder (`dir=None`). Do not catch errors from launching or
  running the compiler itself, and do not retry a compiler that returned a failed `CompileResult` (that could be the
  C's fault). If setup in the system temp folder fails, let the error out.
- The work folder still holds `func.c`/`func.cpp`, `func.o`, and any toolchain intermediates. It no longer receives
  copied headers.

### 3. Cached include and context directory

Still only for sandbox `none` and `bwrap`; WSL and linux-vm keep copying `work/include` as before.

- Cache root: `decompnet-includes` inside the folder the compile's work folder actually went into (the chosen folder,
  or the system temp folder when no chosen folder is used or after the fallback). Thus a RAM disk holds the cache too,
  and a fallback compile builds its cache in system temp.
- Cache key: SHA-256 over a format-version tag, the exact UTF-8 bytes written to `context.h` (newline `\n`), and the
  ordered `cfg.include_dirs` contents: for each directory in order, every file's relative POSIX path and file bytes,
  sorted. Hashing file contents (not only mtimes/sizes) avoids a stale cache after same-size or clock-skewed edits.
  Include dirs are usually small and page-cached; the context header is already in memory.
- Entry layout: `<cache-root>/<key>/` contains exactly what `compiler.py:219-229` built per compile:
  `shutil.copytree(d, entry, dirs_exist_ok=True)` for each include dir in order, CRLF to LF rewritten in copied
  `.h`/`.hpp`/`.hxx`/`.inc`/`.inl` files that contain CRLF, and `context.h` written from `context_header` with
  `encoding="utf-8", newline="\n"`. `context.h` wins over any same-named file from include dirs, as today. A compile
  with no include dirs still caches `context.h`.
- Reuse an existing `<key>/` without rewriting it. If missing, build it in a sibling temporary directory under the
  cache root, then publish it with one atomic `os.rename` to `<key>/`. If another compile published the same key
  first (`FileExistsError`/`OSError` while the final directory exists), delete our temp directory and use the
  published entry. Clean temp leftovers on failure; never let a half-built entry be used.
- Bounded pruning: after publishing a new entry, best-effort delete old entries so at most the newest 8 remain,
  deleting only entries whose mtime is older than an hour (so an entry another compile is still using is never removed;
  compiles time out much sooner). Remove stale `.tmp-*` siblings older than an hour too. Ignore `OSError` from
  pruning; a failed prune must never fail a compile.
- Compiler paths:
  - Sandbox `none`: create no `work/include`. Pass the cache entry path as `{include}` (absolute path) to the command
    substitution in `_compile_as` (`compiler.py:248-250`). Keep `{src}` and `{obj}` in `work`.
  - Sandbox `bwrap`: `_compile_as` still uses `/work/include` for `{include}`. Create an empty `work/include`
    mount-point directory, and have `_wrap` add `--ro-bind <cache-entry> /work/include` **after** `--bind work /work`
    (and after the existing `ro_paths`); do not put the cache entry in `cfg.ro_paths`, which is mounted before the work
    bind. The compiler reads the headers read-only from memory/disk, and the work bind stays writable for `func.c` and
    `func.o`. Thread the cache path from `compile_source`/`_compile_as` into `_exec`/`_wrap` (for example an optional
    argument); `run_in` and WSL/linux-vm calls need no change.
  - C++ retry (`compiler.py:234-237`) uses the same cache entry for both `func.c` and `func.cpp`.
- If building or publishing the cache entry in the chosen folder fails with `OSError`, fall back once to the system
  temp folder for the whole compile (work folder and cache), with the same one log line; errors in the system temp
  folder are real errors. Do not fall back to the old per-compile copy.

### 4. Compiler and m2c temporary files

- For sandbox `none`, create `work/.tmp` and pass an environment to the compiler process in `_exec` with `TMPDIR` on
  POSIX and both `TEMP` and `TMP` on Windows pointing at it, with the rest of `os.environ`. Only `compile_source`'s
  compiler runs get this env (not `run_in`, not WSL/linux-vm; bwrap already has its own `/tmp` tmpfs). This is the
  small `_compiler_env` piece from #357 (`58f7bbe`'s `compiler.py:177-187`), without needing the whole
  `use_work_dir` contextvar framework if a direct parameter is simpler.
- `seeds.run_m2c` (`seeds.py:367`): use `TemporaryDirectory(prefix="decompnet-m2c-", dir=chosen_compile_dir)` when the
  chosen folder is usable; `None` otherwise. If creating it in the chosen folder raises `OSError`, fall back once to
  the system temp folder. m2c is a host process, so this applies wherever m2c runs.

## Tests

Add a focused `tests/test_compile_work_dir.py` (the relevant ideas are in #357's `tests/test_disk_writes.py`, but
that file also tests Require it, mount points, fill counting, WSL and project mode; don't bring those). Use a
stand-in compiler like `[sys.executable, "-c", "import os; open('func.o', 'wb').write(os.getcwd().encode())"]`
unless a test explicitly needs a real compiler; tests without a real compiler must still run everywhere.

- **Work folder in the chosen folder.** With `DECOMP_COMPILE_DIR` set or `compiler.configure_compile_dir(...)`, the
  stand-in's object contains the chosen folder's path as the parent of the work folder; the `decompnet-*` work folder
  is gone after `compile_source`. The env variable comes before the saved setting. `~`, quotes and a path with
  spaces normalize as expected; a relative or missing folder is not used.
- **Fallback.** A missing, relative, unwritable/non-directory chosen folder, and a chosen folder whose creation fails
  with `OSError` during setup, make the compile succeed in the system temp folder and log the warning once across
  repeated compiles (reset the warning when the setting changes). A compiler that exits non-zero returns a failed
  `CompileResult` and is not retried as a folder fallback.
- **Cache reuse.** Compile twice with the same context header and include dir: the same cache directory is used, its
  `context.h`/header files are not rewritten (mtime unchanged), there is one entry under `decompnet-includes`, and for
  sandbox `none` the work folder has no `include/` copy. The command receives the cache directory as `{include}`, and
  a CRLF header is normalized to LF in the cache (a stand-in compiler can read the header bytes at `{include}`).
- **Cache invalidation.** Editing the context header creates a new cache entry with the new `context.h`; editing a
  file in an include dir creates a new entry with the new contents; compiling the first version again reuses the
  original entry. An empty `include_dirs` still caches `context.h`.
- **Concurrent creation.** Several threads compiling the same key at once all succeed, leave one complete entry and
  no `.tmp-*` leftovers (same entry, no corruption).
- **Pruning.** With controlled mtimes, publishing entries leaves at most the newest 8 older entries and never deletes
  an entry modified within the last hour; a pruning `OSError` is ignored and the compile still succeeds.
- **bwrap.** Test the constructed bwrap arguments (or a real bwrap compile when `bwrap` exists and the stand-in is
  reachable): `--ro-bind <cache-entry> /work/include` comes after `--bind <work> /work` and before
  `--chdir /work`; `{include}` is `/work/include`; the work folder contains an empty `include/` mount point and no
  copied header files. Skip the real-bwrap test when bwrap isn't installed.
- **Compiler temp dir.** With sandbox `none`, the stand-in compiler sees `TMPDIR` (or `TEMP`/`TMP` on Windows) inside
  the work folder (`.tmp`), and that folder is gone with the work folder afterwards. A bwrap compile does not get
  this host env override.
- **WSL and linux-vm unchanged.** With `CompilerConfig(..., wsl=True)` or `linux_vm=True`, a chosen compile folder is
  ignored and the include files are still copied into `work/include` as before (stub `_exec`/the run so no WSL/VM is
  needed).
- **m2c.** With a monkeypatched `seeds.available`/`toolchains.venv_bin` and a fake `subprocess.run` (or real m2c when
  installed), `run_m2c`'s asm/context files are made under the chosen folder and removed after, and a failing chosen
  folder falls back to system temp.
- **Settings round trip.** In `tests/test_app_server.py` near `test_rom_library_setting_and_background_lookup`
  (`:1265`), POST `/api/settings` with `compile_dir` (including a path with quotes/`~` where testable), check the
  normalized value in the response, `/api/state`'s settings and `settings.json`, and that clearing it works. Check
  that after the POST a `compile_source` call in the test process works in that folder (the route calls
  `configure_compile_dir`).
- **Test isolation.** Add an autouse fixture to `tests/conftest.py` (currently `:1-35` at `a7b46a0`) that clears
  `DECOMP_COMPILE_DIR` and calls `compiler.configure_compile_dir("")` after each test, so one test's folder doesn't
  leak into the next. 00-README.md's project-test rules still apply.
- If the new Settings panel adds JS behavior beyond binding input, Save and Choose folder to existing helpers, add a
  small `tests/gui_*.js` test and register it in `tests/test_gui.py` like the others; the simple bindings match the
  ROM library panel, which has no separate GUI harness test. Then run `uv run ruff check src tests projects` and the
  full pytest suite as 00-README.md says.

## Commit and PR

- Branch `perf/compile-work-directory` from `upstream/main` (`a7b46a0` or later). It is not stacked on #357 and
  doesn't wait for brief 72; it can land in parallel.
- Suggested title: `Compiles work in a folder you choose and cache headers once` (so the squash-merge subject says
  what changed).
- `PR.md`: say it's split from #357 (brief 21); list that it adds the Settings/`DECOMP_COMPILE_DIR` compile folder,
  the content-addressed cached include/context directory used in place (`{include}` or bwrap `--ro-bind`), the
  unsandboxed compiler temp env and m2c's temp folder. Say plainly that WSL compiles, the macOS Linux runner and
  PROJECT/fork-mode builds still write where they did, and are later PRs/briefs. Use the review/split notes from
  brief 21, and follow 00-README.md's deliverable rules (no attribution line unless code came from another fork/PR).
- **Not in this PR:**
  - WSL staging, WSL `/dev/shm` probing, `\\wsl.localhost` UNC work folders, `wsl.path` UNC handling, WSL script
    location/TMPDIR and `wsl.sees` - a later brief (brief 21 has the notes).
  - The macOS Linux runner's transfer file and Docker disk.
  - Picking `/dev/shm` automatically without a setting, mount-point tracking, 256 MB/free-space checks, fill
    counting, one-retry when a compile fails because the folder filled, `Require it`/`WorkDirProblem`, status/Check
    endpoints, home-page notice, and startup logging of where compiles work.
  - Caching or avoiding copies for WSL/linux-vm compiles (they stay on the old `work/include` copy path).
  - PROJECT/fork-mode objects, ninja `builddir` and junctions (`forks/memory.py`), Wine `_CL_*` files, and database
    or claim changes (brief 72/#398).
  - Hard links, symlinks, pipes/stdin compilers, or a per-compile copy fallback for headers.
