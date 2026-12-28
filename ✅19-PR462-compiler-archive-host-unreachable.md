# Fix 19: the compiler packs no longer depend on decomp.dev's file host, and a game built with your own Visual C++ doesn't ask for a pack

Severity: high while the host fails for a user (no GameCube, Wii or 2005-2010 PC game can be started), else low. Read 00-README.md first for
setup, tests and the deliverables. Line numbers here are at `724b4d5` (upstream/main on 2026-12-25). Branch:
`fix/compiler-archive-on-github`.

## The report

From the project's Discord, 2026-12-24 (https://discord.com/channels/1561492647065948242/1586039393997553795/1586132938511089694), with
1.0.11-alpha.4 on windows-x86_64. In short: decomp.dev has been sunset and the compilers' links "are taken down (permanently)"; a new project
from a Visual C++ 2012 "Hello world!" .exe requires the tick that installs Visual C++ 2005, 2008 and 2010; that install fails with a
certificate error; and the tick is required even with the user's own compiler set up and selected.

```text
msvc2005: installing Microsoft Visual C++ 2005, 2008 and 2010 (PC) [proprietary]
  downloading https://files.decomp.dev/compilers_20251118.zip
  ...
  decompnet/toolchains.py, line 646, in _install:   _download(part["url"], archive, log)
  decompnet/toolchains.py, line 403, in _download:  urllib.request.urlopen(req, timeout=120, context=_tls())
  truststore/_windows.py, line 499:  ssl.SSLCertVerificationError: ("The certificate's CN name does not match the passed value.",)
urllib.error.URLError: <urlopen error ("The certificate's CN name does not match the passed value.",)>
```

It came with six pictures:

1. The whole window (v1.0.11-alpha.4). On the left, one project (the N64 demo, 0.00%). On the right, the dropped `CONSOLEAPPLICATION1.EXE`:
   Windows PC, "Windows program (.exe)", 8 KiB, entry 0x0040129A, "Ghidra + objdiff", and the Beta note. "This is my own copy" is ticked. Compiler
   is "Let decompdecomp pick (from the program itself)". The box "Install Visual C++ 2005, 2008 and 2010 ... (about 600 MB): this game's program
   says it's one of them" isn't ticked, and **Start decompiling** is greyed out.
2. The same card with Compiler set to "your Visual C++ 2012 (17.0.50727.1)". The install box is still there, not ticked, and Start decompiling
   is still greyed out.
3. The same, with the install box ticked: only now can Start decompiling be clicked.
4. "Installing Visual C++ 2005-2010…", "starting", with Details open: `msvc2005: installing Microsoft Visual C++ 2005, 2008 and 2010 (PC) [proprietary]`.
5. "Couldn't import Visual C++ 2005-2010", the certificate error in red, and the buttons Try another file, Copy for a bug report, Show the full
   log and Report it.
6. The same with "What happened" open: the end of the traceback above. The log box is wider than the card and runs out of its right edge.

## What was checked (2026-12-25)

| Claim | Found |
|---|---|
| decomp.dev has been sunset | True. Its page says the index and adding projects are off, and that project pages and history stay. It says nothing about files.decomp.dev. |
| The compilers' links are permanently down | The site gave a certificate error. It answered again on 2026-12-25, but a sunset site can't be relied on: the user decided to stop using it, believing the sunset is the cause and that it will get worse. |
| The tick is required even with an own compiler selected | True, and still so on main. `setupCompilers` (`home.js`) shows the consent whenever the program's pack isn't installed, never looks at the compiler picked, and `updateAnalyse` disables the button until it's ticked. |
| The import itself needs the pack | **False.** `scratch.create` skips the pack check for an own compiler (`own`), and `tool_args` accepts own copies alone (PR #416, in this alpha). Only the page asks. |

The archive is one host's for four parts of three packs in `toolchains.toml`: `mwcc` (all of it: every GameCube and Wii game), `msvc` 7.1 (two runtime
DLLs, Windows only), and `msvc2005` 10.0 and 10.0SP1 (`msvcp100.dll`). `_install` stops at the first part that fails and removes the pack's folder, so for
one DLL of 420 KB none of the pack's six compilers is installed, though their 600 MB are already downloaded.

The same file, byte for byte (77,332,914 bytes, sha256 `69b0d498…0d1c`, downloaded and checked), is a GitHub release asset:
`https://github.com/archaic-toolchains/decompdev-compilers/releases/download/2026-11-10/compilers_20251118.zip`.

**2026-12-26:** #462 [n-delic], open, does step 2 below another way: each compiler says which `pack` it needs, and `pack_by_version` is empty for a version only
the user has. Read it before touching step 2, and keep only what it leaves. It doesn't cover "Let decompdecomp pick" for a 64-bit program, nor linker versions 3.x and
4.x. Step 1 is in no other PR; files.decomp.dev answered that day, with a valid certificate. This brief's diff no longer applies to main (`home.js`).
The user offered this branch to #462's author that day, and asked them to settle the address too. Not answered on 2026-12-27: ask the user before starting.

**2026-12-27:** #473 [n-delic], merged, downloads open-source packs from the project's own mirror first. It leaves proprietary packs out, and all the packs with a
`files.decomp.dev` address are proprietary, so step 1 is still needed. It changed `toolchains.py`, not `toolchains.toml`.

**2026-12-28:** #462 has all of this brief, checked against the branch (`b872991`): the new address, 64-bit programs, the old linkers and the tests. The user approved
it, and it merged that day, so this brief is done and got no PR of its own. The first point of "Left out" stays open, as the user's review says.

## What to do

1. **`toolchains.toml`**: the four parts' `url` becomes the GitHub address; the sha256 stays. No second address or fallback (the user's decision): each
   part has one pinned address. A part's `url` is in its install's fingerprint (`toolchains.fingerprint`, `changed`), so those who have `mwcc` or
   `msvc2005` (and `msvc` on Windows) are asked to install it again. The file's name and sha256 are the same, so the copy in `.downloads` is used.
2. **`home.js`, `setupCompilers`**: the consent shows only when the compiler picked comes from a pack. Picking one of the user's own hides it and
   lets Start decompiling go; picking another shows it again. The page needs to know which compilers are the user's own:
   `Console.describe` says so (`own`), from what the console lists itself (`fixed_compilers`), not from a name or an id's spelling.
   With "Let decompdecomp pick", it hides when the import would take the user's own copy: the PC console's `describe` lists the versions the packs
   don't have and the user does (`own_versions`), and the page reads the program's version as `scratch.describe` does.
3. **CONTRIBUTING.md**, "Adding a compiler to a console": decomp.dev's archive is on GitHub.

## What must keep working

- "Let decompdecomp pick" (with no copy of the game's version) and every pack compiler still ask for consent when the pack isn't installed. Nothing proprietary is installed without the tick.
- ROM consoles' compiler lists, which use the same `<select>`, never show the pack's consent.

## Tests

- `tests/gui_polls.js` and `tests/test_gui.py`: a PC game with an own compiler picked needs no consent, and with a pack's or none picked it does.

## Left out

- A game of a version the packs have, but of a build they don't, also builds with the user's own copy; "Let decompdecomp pick" still asks there.
- Installing the rest of a pack when one part fails.
- The log box in picture 6 running out of its card.
- Community decomps whose own build scripts download from files.decomp.dev: those are theirs.
