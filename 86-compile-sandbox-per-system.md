# Fix 86: compiles run in each system's own sandbox (Landlock, sandbox-exec, AppContainer) instead of bwrap

Severity: high. On Ubuntu 23.10 and later, every Linux ROM compile fails when bwrap is installed, and an Ubuntu
24.04 desktop almost certainly has it. Read 00-README.md first for setup, tests and the deliverables. Line numbers
here are at `9161cc5` (upstream/main on 2026-12-20).

This is one change: the compiler sandbox moves from bwrap, which only Linux had, to the sandbox each system has
for an unprivileged program. It is done three ways, one per system. Verify every claim below before building, and
say so if any of it shouldn't be done.

**Overlap with PR #431 (brief 73):**
- #431 adds a bwrap branch to `_setup_compile` and `_wrap` (the header cache mounted at `/work/include`) and a
  Linux CI matrix, `check (bwrap)` and `check (none)`, whose bwrap job loads an AppArmor profile. If #431 merges
  first, this PR removes all of those.
- #431's `include/` link (a symlink, or a junction on Windows) then serves every system.
- #431's tests that assume `/work` or bwrap change with this PR.

## Why

### bwrap fails on Ubuntu 23.10 and later

Ubuntu 23.10 added a restriction, on by default in 24.04: a program may create a user namespace but gets no rights
in it unless an AppArmor profile for that program allows `userns`. bwrap builds its sandbox in a user namespace,
so it fails with:

```text
bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted
```

`_sandbox_mode` (`src/decompnet/compiler.py:94-101`) picks bwrap whenever `shutil.which("bwrap")` finds it, so on
such a machine every compile fails:
- agents' attempts and the judge (`compile_source`, `:207`);
- project exports (`run_in`, `:198`, used by `rom/export_build.py:221` and `consoles/gba/export_build.py:160`).

Nothing names the problem:
- Agents get bwrap's message as the compile log and take it for a fault in their C.
- An import concludes the game's types "don't compile" and moves them to `debug_types.h`
  (`app/engine/importing.py:396`).
- `test_compilers` (`importing.py:403`) finds no compiler that matches.

Evidence (2026-12-21):
- **GitHub's `ubuntu-24.04` runner with bubblewrap installed:** #431's first run had 73 failures and 96 errors, all
  with that message.
- **A colima VM** (Ubuntu 24.04.4, aarch64, kernel 6.8, `apparmor_restrict_unprivileged_userns=1`), as a normal
  user. #431's exact bwrap command:
  - failed without a profile;
  - worked with `profile bwrap /usr/bin/bwrap flags=(unconfined) { userns, }` loaded;
  - failed again once it was removed.
- **Ubuntu 24.04's package index:** `bubblewrap` is a dependency of `nautilus`, `xdg-desktop-portal`,
  `libgnome-desktop-3-20t64`, `libgnome-desktop-4-2t64`, `libwebkit2gtk-4.1-0` and `flatpak`. **Not verified on a
  real desktop install:** check this first.

Getting bwrap back needs root: the profile above, or `sysctl kernel.apparmor_restrict_unprivileged_userns=0`,
which lifts the restriction for every program on the machine. Neither is something the app should require.

### macOS and Windows have no sandbox at all

`_sandbox_mode` returns `none` there. A compile is held only by:
- `check_source` (`compiler.py:58-69`: no absolute or `..` includes, no inline asm);
- the resource limits (`LIMITS`, `:28`, applied by `prlimit` where it exists);
- the fact that a compiler doesn't run the C it compiles.

### What bwrap does today, all of which needs a replacement (`_wrap`, `compiler.py:110-131`)

1. **Isolation.** Only `/usr`, the toolchain (`cfg.ro_paths`) and the work folder are visible. `/tmp` is private,
   and with `--unshare-all` there's no network and no other process.
2. **The i386 loader.** Old i386 compilers hard-code `/lib/ld-linux.so.2`. bwrap mounts the pinned loader there,
   with `LD_LIBRARY_PATH=/opt/rt32` (`:121-125`). Five toolchains need `runtime-i386`.
   - Without bwrap, a native Linux host needs its own 32-bit loader (`libc6-i386`).
   - WSL and the Linux runner already avoid this with wrapper scripts that start each i386 program through the
     pinned loader: `wsl.wrap_i386` (`src/decompnet/wsl.py:262-276`, applied at install by
     `toolchains.py:698-700`) and `linuxvm_worker.py:40-53`.
3. **The `/work` path.** The compiler sees `/work`, not the host path (`_root`, `:104-107`).

## The three sandboxes, as tested

- **Linux, Landlock.** A security module a program applies to itself, with no root and no namespace, so Ubuntu's
  restriction doesn't touch it. It needs kernel 5.13 (2021); blocking TCP needs version 4 of its interface (kernel
  6.7, 2024). It blocks access but doesn't hide paths.
  - Tested on the colima VM (kernel 6.8, Landlock version 4) as a normal user, with a 35-line Python launcher
    that applies the rules and then runs the command. Allowed: read and execute on `/usr`, `/lib`, `/etc`,
    `/proc`, `/bin`; everything in the work folder. Denied: writing outside the work folder, reading another
    folder, reading `$HOME` and a TCP connection.
  - The calls are `landlock_create_ruleset`, `landlock_add_rule`, `prctl(PR_SET_NO_NEW_PRIVS)` and
    `landlock_restrict_self`: syscalls 444-446 on both x86-64 and arm64.
- **macOS, `sandbox-exec`.** Tested on macOS 26.6.1 with a five-line profile. Allowed: writing in the work
  folder. Denied: writing outside it, reading a chosen folder and the network. It took about 9 ms and printed no
  deprecation warning.
  - Apple marks it deprecated and has published no replacement for programs outside the App Store:
    apple/containerization#737, open since 2026-05-12, asks Apple for a timeline, with no answer yet.
  - Other tools build on it (darwin-k8s, per that issue). Watch that issue; if it's ever removed, macOS returns
    to `none`.
  - `/dev/null` must be allowed for writing (the test's first profile denied it).
- **Windows, AppContainer.** Not tested: there's no Windows machine here. **Prototype it first and report.** From
  the documentation, to be confirmed:
  - **The profile:** `CreateAppContainerProfile` once per user. It persists (it's kept in the registry), and later
    starts reuse it.
  - **Folder access:** a process in an AppContainer reads system folders (Windows, Program Files) and nothing of
    the user's unless a folder's permission list (ACL) gives the container's SID access.
    - Grant read and execute on the toolchains folder and each own Visual C++ copy, and full access on the folder
      compiles work in.
    - Setting an inheritable entry on a folder writes the security descriptor of every file under it once. That's
      one write per file, once, not per compile, and it persists across starts.
    - Work folders created later inherit the entry when they're made, with no extra writes.
    - Check for the entry at startup and add it only when it's missing.
  - **The network:** a container with no capabilities has none.
  - **Starting it:** `CreateProcessW` with `STARTUPINFOEX` and `PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES`,
    through ctypes. `subprocess.Popen` can't pass that attribute, so pipes, the timeout and the Job Object
    (`limits.popen_in_job`, since PR #422) have to be done around it.
  - **Changing ACLs on the user's own Visual C++ copy** is a change to the user's folders. Say so in the PR, and
    check that it needs no admin rights (it shouldn't, for folders the user owns).

## What the PR does

1. **One sandbox per system, in `_wrap`.**
   - `sandbox = "auto"` (the default, `project.py:87,115`) means the system's own sandbox when it's available,
     else `none`.
   - `bwrap` is removed. No project config in the repo names it. An old config that says `"bwrap"` is treated as
     `"auto"`.
2. **Linux, a Landlock launcher.** A small module (for example `src/decompnet/landlock.py`) is run as
   `sys.executable -I -m decompnet.landlock <rules> -- <compiler...>`. It applies the rules and `exec`s the
   compiler, so the rules cover the compiler and everything it starts.
   - Allowed:
     - read and execute on the system's library and program folders, the toolchain (`cfg.ro_paths`) and
       `runtime-i386`;
     - read on the header cache entry (#431);
     - everything in the work folder;
     - writing to `/dev/null`.
   - TCP is denied when the interface is version 4 or later.
   - **Measure the per-compile cost of starting Python.** If it matters, apply the rules in the parent between fork
     and exec instead: `preexec_fn`, which Python warns about in threaded programs, so it needs care.
3. **Linux, i386 compilers.** Wrap them at install on native Linux too: extend the condition at
   `toolchains.py:698`, using `wsl.wrap_i386`. Re-wrap an existing install on first use when its wrappers are
   missing. Then `runtime32`'s mounts go away.
4. **macOS, `sandbox-exec -p <profile>`.**
   - The profile allows by default, then:
     - denies `network*`;
     - denies writing outside the work folder and `/dev/null`;
     - denies reading under `$HOME` except the toolchains, the own kits, the work folder and the header cache.
   - Reading system folders stays allowed, because dyld needs them.
   - wibo-run compilers run inside it too.
5. **Windows, AppContainer**, as above: the profile once, the ACL entries once and checked at start, and
   `CreateProcessW` with the security capabilities.
6. **No more `/work`.** `_root` is the real work path on every system, as `none` is today. #431's `include/` link
   serves every system, and messages lose the work path as before (`compiler.py:267`).
7. **WSL.** Check whether the WSL 2 kernel has Landlock (`/sys/kernel/security/lsm`). If it does, the same
   launcher runs inside WSL; if not, it's `none` there. The macOS Linux runner keeps its container's isolation,
   unchanged.
8. **When a system's sandbox isn't available** (an old kernel, Landlock turned off, `sandbox-exec` gone, a failed
   AppContainer setup):
   - compiles run with `none`, and one warning names why;
   - `/api/state` (`app/routes/state.py:52` has `linux_vm`) gains `"sandbox": {"kind": "landlock" |
     "sandbox-exec" | "appcontainer" | "none", "why": ...}`;
   - the UI shows it where the Linux runner's status is shown.
9. **`DECOMP_SANDBOX=none`** forces `none` for one launch, as `DECOMP_COMPILE_DIR` does for the folder. CI needs it
   to test `none` with real compilers, and a user needs it when a sandbox misbehaves.
10. **`docs/GUIDE.md`, `AGENTS.md:141` and `CONTRIBUTING.md:298-299`** say what each system's sandbox is and how
    to tell when it's off.

## Tests

- **On each system, a real escape test.** A stand-in compiler (Python) tries to write outside the work folder,
  read a file under a temp "home" folder and make a TCP connection. All three are denied, and the compile in the
  work folder succeeds. It skips only where the system's sandbox is unavailable, and says why.
- **Unavailable:** with the check monkeypatched to "no", compiles run with `none`, one warning is logged and
  `/api/state` says so.
- **`DECOMP_SANDBOX=none`** gives `none`.
- **i386 wrappers on native Linux:** an install wraps the dynamic i386 programs, and an existing unwrapped install
  is wrapped on first use. A stand-in ELF header is enough, as in the WSL tests.
- **The header cache entry (#431)** is readable inside the sandbox, and writes into it are denied.
- **CI** (`.github/workflows/check.yml`):
  - **Linux:** a matrix of `sandbox: [auto, none]`, `none` through `DECOMP_SANDBOX`. The `auto` job first prints
    `/sys/kernel/security/lsm` and fails if Landlock is missing, so it can't quietly test `none` twice. It replaces
    #431's bwrap job; no bwrap and no AppArmor profile are installed.
  - **macOS (both runners):** `auto` is `sandbox-exec`.
  - **Windows:** `auto` is AppContainer.
  - The demo builds (`tests/test_consoles.py`) run on every job, so the real compilers run in every sandbox.

## Commit and PR

- Branch: `feat/compile-sandbox-per-system`, from `upstream/main`, or from main after #431 if it has merged.
- Suggested title: `Compiles run in each system's own sandbox (Landlock, sandbox-exec, AppContainer) instead of
  bwrap, so Ubuntu 23.10 and later can compile`.

## Not in this PR

- The macOS Linux runner, which keeps its container's isolation.
- WSL, if its kernel has no Landlock: `none` there, said in `/api/state`.
