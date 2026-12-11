# Study 30: generate a database of signatures for libraries (CHARM)

Severity: feature study (not a bug). Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at `906cf90` (main on 2026-12-04). Deliverable: not a code fix yet — a research write-up plus, if it seems worth doing, one brief per PR-sized step. Nothing here has been built; treat it as a feasibility study for the agent who picks it up.

## The question

IDA ships FLIRT signatures (https://docs.hex-rays.com/core/flirt): compact patterns that let a disassembler recognize library functions by name instead of leaving them anonymous. Are there public collections like that, and how hard would it be to generate one ourselves — without copying signatures from any proprietary source?

The user would like to call it CHARM — Code Heuristic Analysis and Recognition Matching.

## Why it matters for decompdecomp

decompdecomp matches functions in programs against library functions it already knows. A usable, self-built signature database (FLIRT `.sig`/`.pat`, Ghidra FID, or both) would let it name functions from statically linked libraries it has never seen built, without needing the library's PDB or debug info.

## Existing public collections (research these first)

- [FLIRTDB (Maktm)](https://github.com/Maktm/FLIRTDB) — community-maintained IDA FLIRT signatures.
- [IDA_FLIRTDB](https://github.com/gridgentoo/IDA_FLIRTDB) — another community FLIRT collection.
- [Rizin sigdb](https://github.com/rizinorg/sigdb) — Rizin's FLIRT signature database, with reproducible signature sources; signatures are kept separate from the source-generation infrastructure, which is a good model to copy.
- [Mandiant capa signatures](https://github.com/mandiant/capa/tree/master/sigs) — FLIRT signatures for Microsoft runtimes and common libraries.

Start with Rizin's sigdb and Maktm's FLIRTDB.

## Ghidra's alternative: Function ID (FID)

Ghidra identifies known functions by hashing function bodies instead of FLIRT pattern matching (`.fidb` databases), and FID databases can be generated directly from compiled libraries with Ghidra itself:

- [Ghidra Function ID documentation](https://github.com/NationalSecurityAgency/ghidra/blob/master/Ghidra/Features/FunctionID/src/main/doc/fid.xml)
- [Ghidra official data repository](https://github.com/NationalSecurityAgency/ghidra-data)

That means one build pipeline could emit both FLIRT and FID databases.

## Microsoft RIFT (closest existing infrastructure)

- [Microsoft RIFT](https://github.com/microsoft/RIFT) automates signature generation for Rust crates and binaries: IDA FLIRT signatures, Ghidra FID databases, plus compiler/crate metadata. Examine its architecture before designing anything new — it is the closest thing to what we want, though its scope is primarily Rust.

## How to build one (design sketch)

Library sources → version discovery → build orchestrator (GCC, Clang, MSVC × x86-64, x86, ARM64) → object extraction → signature generation (FLIRT and/or FID) → signature database, with metadata per signature:

```json
{
  "library": "zlib",
  "version": "1.3.1",
  "compiler": "gcc",
  "compiler_version": "13.2",
  "architecture": "x86_64",
  "platform": "linux",
  "optimization": "O2",
  "lto": false,
  "static": true
}
```

Don't build everything from scratch: harvest precompiled libraries from package repositories (Debian/Ubuntu, FreeBSD ports, vcpkg, Conan Center, MSYS2, Homebrew, Fedora) — they carry version/compiler/architecture metadata — and extract objects from static archives (`.a`, `.lib`). Use source builds only for configurations the repositories don't have.

Build-configuration matrix (one library version can need many signature sets):

- optimization level (-O2 vs -O3)
- LTO vs non-LTO
- debug vs release
- static vs shared
- architecture-specific optimizations
- preprocessor definitions
- compiler runtime and ABI
- link-time transformations

That can easily be millions of combinations per library: do not attempt exhaustive coverage. Prioritize configurations by how often they appear in real-world binaries, and start with commonly statically linked libraries (glibc/musl/uClibc, libstdc++/libc++, zlib/zstd/LZ4/liblzma, OpenSSL/mbedTLS/libsodium, libcurl/nghttp2/c-ares, protobuf/flatbuffers/msgpack, FFmpeg, SQLite, Boost/fmt/Abseil, SDL2/SDL3/GLFW/OpenAL).

## Difficulty (from the research)

| Component | Difficulty |
|---|---|
| Source acquisition | Low |
| Version enumeration | Medium |
| Automated compilation | Medium |
| Architecture/compiler matrix | Medium–High |
| Object extraction | Low |
| FLIRT generation | Low–Medium |
| FID generation | Medium |
| Duplicate/conflict resolution | Medium |
| Metadata and indexing | Medium |
| Continuous integration | Medium |
| Comprehensive coverage | Very High |

Signature generation itself is easy; managing versions and build configurations is the hard part.

## Suggested scope for decompdecomp

Decide (a) which signature format(s) to emit, (b) whether this lives in the decompdecomp repo or a sibling project, (c) the first ~5 libraries and configurations, and (d) how decompdecomp would consume the database (function naming, conflict handling). Then write one brief per PR-sized step: collector, builder, generator, integration.

## What Ghidra's own databases leave to CHARM (from study 39 and brief 50)

Brief 50 (PR 394 if it keeps that number) names and sets aside a PC or Xbox game's library functions with Ghidra's
Function ID and the databases Ghidra ships: Visual C++ 6.0 to 2019's runtime, MFC and ATL, x86 and x64 only. It
also answers (d) for PC: a match goes to `functions.json`'s `"names"` and `config/<version>/set_aside.json`.
What no shipped database covers, and so falls to this study:

- **PS4**: games built with clang against Sony's libraries. Ghidra's databases matched nothing on clang/gcc x86-64
  code (study 39). Signatures would come from the user's own SDK's libraries (`.a`, `.prx`): a Function ID database
  built from them (Ghidra's "Populate FidDb", or its headless scripts) or a byte matcher like
  `consoles/xbox/xdklib.py`. Never shipped by decompdecomp.
- **GameCube and Wii**: dtk's own signatures cover part of the SDK (brief 57); the rest needs PowerPC signatures
  from the user's own SDK.
- **DS**: nothing recognises library code yet (study 58), and ARM/Thumb signatures would come from the user's own
  SDK.
- **PC**: Visual C++ .NET 2002 (7.0), 2013 and 2022, and middleware beyond the 2019 database's compression
  libraries. Brief 51 covers the game's own Visual C++ libraries byte for byte.

## What this study is NOT

Do not copy signatures out of IDA, Rizin, Mandiant, or anywhere else whose license is unclear. This is about building generation infrastructure from open sources only.
