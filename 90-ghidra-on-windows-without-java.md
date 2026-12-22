# Fix 90: on Windows without Java, the app says Ghidra is ready, and it can't run

Severity: medium (Windows users without a JDK can't import a PC game). Read 00-README.md first. Found 2026-12-22 on the
user's Windows PC while testing brief 87; the code is main's (`src/decompnet/toolchains.py`, `forks/ghidra.py`). Verify
every claim: only the failure and the install's output were seen, the rest is from reading.

## What happens

Installing Ghidra on Windows with no JDK said `jdk: installing Java development kit (Eclipse Temurin 21) (Linux build, runs
in WSL 2)`. Ghidra itself runs on Windows, so an import then fails:

    Ghidra didn't run: ERROR: The 'java' command could not be found in your PATH or with JAVA_HOME.

## Why

- `toolchains.toml`'s `[jdk]` has parts for Linux and macOS, none for Windows. With WSL, `via_wsl` then takes the Linux one.
- `ghidra.java_home()` gives that folder (`toolchains/wsl/jdk`) as `JAVA_HOME`, which has no `java.exe`.
- `ghidra.available()` only asks whether `jdk` is installed, so it says True.

CI doesn't see it: its Windows job installs Java with `actions/setup-java`.

## What the PR does

Add Temurin 21's Windows x64 build to `[jdk]` (a `.zip`, from the release the others are from, with its SHA-256). Check
that `binary_name` (`bin/java`) and `subdir` fit it, and that a computer that has the Linux one gets the Windows one.

## Tests

On Windows with no Java on the PATH: `java_home()` is a folder with `bin/java.exe`, and a PC import works. In CI: with
`toolchains.current_platform` as `windows-x86_64` and WSL there, `get("jdk").via_wsl` is False.
