#!/usr/bin/env python3
"""Link small programs with every Visual C++ link.exe found, through wibo builds and through wine, and compare.

    python3 -I wibo-link-matrix.py --packs DIR [--packs DIR ...] --wibo NAME=PATH [--wibo NAME=PATH ...] \\
        --wine PATH --prefix DIR [--only 9.0SP1,7.1] [--cl NAME=PATH] [--out DIR]

--packs: a folder of Visual C++ versions, each with Bin/cl.exe and Bin/link.exe (decompdecomp's msvc, msvc2005 and
msvc2015 toolchains). --wibo: a wibo to test, with the name the table gives it. --prefix: a wine prefix of its own
(made if missing), never ~/.wine. --cl: a second wibo, whose cl.exe must make the same objects as the first --wibo's.

Each source is compiled with /O2, /O1 and /Od, with and without /GL, by cl.exe under wine. Each object is then linked
into a DLL and put into a library (link.exe /lib) by wine and by every wibo. A cell counts the runs that exited 0 and
made the file wine made; only timestamps are left out of the comparison. Runs on Linux and macOS, Python 3.10 or newer.
"""

import argparse
import collections
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCES = {
    "inline.c": "int g = 5;\nstatic int h(int a) { return a * 3 + g; }\n"
                "__declspec(dllexport) int f(int a, int b) { return h(a) ^ h(b); }\n",
    "calls.c": "int g;\nint a1(int x, int y, int z) { return x * y - z + g; }\n"
               "__declspec(dllexport) int f(int x) { int i, s = 0; for (i = 0; i < x; i++) s += a1(i, s, x); return s; }\n",
    "switch.c": "__declspec(dllexport) int f(int x) { switch (x) { case 0: return 7; case 1: return 11; case 2: return 2;\n"
                "case 3: return 99; case 4: return -4; case 5: return 1234; case 6: return 8; default: return x * x; } }\n",
    "float.c": "int _fltused;\n__declspec(dllexport) double f(double a, float b) { double s = 0; int i;\n"
               "for (i = 0; i < 8; i++) s += a * b + i; return s; }\n",
    "struct.c": "struct V { int x, y; short s; char c[6]; };\n__declspec(dllexport) int f(struct V *v, int n) { int i, t = 0;\n"
                "for (i = 0; i < n; i++) { v[i].x += v[i].y; v[i].s = (short)i; t += v[i].c[i % 6]; } return t; }\n",
    "strings.c": 'static const char *const T[] = { "red", "green", "blue", "a longer string" };\n'
                 "__declspec(dllexport) int f(int i) { const char *p = T[i & 3]; int n = 0; while (*p++) n++; return n; }\n",
    "fnptr.c": "static int add(int a, int b) { return a + b; }\nstatic int sub(int a, int b) { return a - b; }\n"
               "static int (*const T[2])(int, int) = { add, sub };\n"
               "__declspec(dllexport) int f(int k, int a, int b) { return T[k & 1](a, b); }\n",
    "class.cpp": "struct B { virtual int v(int) = 0; int n; };\nstruct D : B { int v(int x) { return x * n; } };\n"
                 'struct E : B { int v(int x) { return x - n; } };\nextern "C" int _purecall() { return 0; }\n'
                 'extern "C" __declspec(dllexport) int f(int k, int x) { D d; E e; d.n = 3; e.n = 4;\n'
                 "B *b = k ? (B *)&d : (B *)&e; return b->v(x); }\n",
    "template.cpp": "template <class T> T mx(T a, T b) { return a < b ? b : a; }\n"
                    "template <int N> struct F { enum { v = N * F<N - 1>::v }; };\ntemplate <> struct F<0> { enum { v = 1 }; };\n"
                    'extern "C" __declspec(dllexport) int f(int a, int b) { return mx(a, b) + mx<short>((short)a, (short)b) + F<6>::v; }\n',
}
SECONDS = 120


def run(command, where, env):
    try:
        done = subprocess.run(command, cwd=where, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    said = (done.stdout + done.stderr).decode("latin-1").strip().splitlines()
    return done.returncode, said[-1].strip() if said else ""


def without_times(data: bytes) -> bytes:
    """A DLL, library or object with its timestamps zeroed."""
    d = bytearray(data)
    if d[:2] == b"MZ":
        pe = struct.unpack_from("<I", d, 60)[0]
        d[pe + 8:pe + 12] = bytes(4)
        count, size = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
        sections = [struct.unpack_from("<4I", d, pe + 24 + size + 40 * i + 8) for i in range(count)]
        rva = struct.unpack_from("<I", d, pe + 24 + 96)[0]  # the export directory has one too
        for virtual, at, raw, offset in sections:
            if rva and at <= rva < at + max(virtual, raw):
                d[rva - at + offset + 4:rva - at + offset + 8] = bytes(4)
    elif d[:8] == b"!<arch>\n":
        at = 8
        while at + 60 <= len(d):
            size = int(d[at + 48:at + 58])
            d[at + 16:at + 28] = b"0" * 12
            at += 60 + size + (size & 1)
    else:
        d[4:8] = bytes(4)
    return bytes(d)


def tool(folder: Path, name: str) -> Path | None:
    return next((p for p in folder.iterdir() if p.name.lower() == name), None) if folder.is_dir() else None


def made(path: Path) -> bytes | None:
    return without_times(path.read_bytes()) if path.is_file() else None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--packs", action="append", required=True, type=Path)
    p.add_argument("--wibo", action="append", required=True)
    p.add_argument("--wine", required=True)
    p.add_argument("--prefix", required=True, type=Path)
    p.add_argument("--only", default="")
    p.add_argument("--cl", default="")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    wibos = {n: str(Path(w).expanduser().resolve()) for n, w in (x.split("=", 1) for x in a.wibo)}
    other = a.cl.split("=", 1) if a.cl else None
    out = (a.out or Path(tempfile.mkdtemp(prefix="wibo-links-"))).resolve()
    # (a small environment of its own: a large one made wine crash at its start on one computer)
    env = {k: os.environ[k] for k in ("HOME", "PATH", "TMPDIR", "USER") if k in os.environ}
    a.prefix.mkdir(parents=True, exist_ok=True)
    env |= {"WINEPREFIX": str(a.prefix.resolve()), "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "mscoree,mshtml="}
    run([a.wine, "wineboot", "-u"], ".", env)
    only = set(a.only.split(",")) if a.only else None
    versions = sorted((d for pack in a.packs for d in pack.expanduser().resolve().iterdir() if tool(d / "Bin", "link.exe")
                       and not d.name.endswith("-x64") and (only is None or d.name in only)),
                      key=lambda d: (float(d.name.split("SP")[0]), d.name))
    good, total, why, objects = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for home in versions:
        v, cl, link = home.name, str(tool(home / "Bin", "cl.exe")), str(tool(home / "Bin", "link.exe"))
        for opt in ("/O2", "/O1", "/Od"):
            for gl in (True, False):
                if gl and float(v.split("SP")[0]) < 7:
                    continue  # (6.0 has no /GL)
                for name, text in SOURCES.items():
                    d = out / v / (opt[1:] + ("-GL" if gl else "")) / name.replace(".", "-")
                    d.mkdir(parents=True, exist_ok=True)
                    (d / name).write_text(text)
                    flags = ["/nologo", "/c", opt, *(["/GL"] if gl else []), *(["/GR-"] if name.endswith("cpp") else []),
                             *(["/GS-"] if float(v.split("SP")[0]) >= 8 else [])]
                    obj = d / "a.obj"

                    def compiled(runner):
                        obj.unlink(missing_ok=True)
                        code, said = run([runner, cl, *flags, "/Foa.obj", name], d, env)
                        return made(obj) if code == 0 else None

                    if other and not gl:  # (a /GL object holds the time inside its intermediate code too)
                        first = compiled(next(iter(wibos.values())))
                        if first is not None:
                            objects[v, "n"] += 1
                            objects[v] += first == compiled(str(Path(other[1]).expanduser().resolve()))
                    if compiled(a.wine) is None and compiled(a.wine) is None:
                        sys.exit(f"{v}: cl.exe didn't compile {name} under wine")
                    for what, file, command in (
                            ("dll", d / "o.dll", ["/nologo", "/DLL", "/NOENTRY", "/NODEFAULTLIB", "/OPT:REF",
                                                  *(["/LTCG"] if gl else []), "/OUT:o.dll", "a.obj"]),
                            ("lib", d / "o.lib", ["/lib", "/nologo", "/OUT:o.lib", "a.obj"])):
                        file.unlink(missing_ok=True)
                        code, said = run([a.wine, link, *command], d, env)
                        reference = made(file)
                        if code != 0 or reference is None:
                            sys.exit(f"{v}: link.exe failed under wine on {name} ({what}, exit {code}): {said}")
                        for w, path in wibos.items():
                            file.unlink(missing_ok=True)
                            code, said = run([path, link, *command], d, env)
                            key = (v, gl, what, w)
                            total[key] += 1
                            same = made(file) == reference
                            good[key] += code == 0 and same
                            if code != 0 or not same:
                                why[v, gl, what, w, said[:90] if said.startswith("wibo:") else
                                    f"exit {code}, {'the same file' if same else 'another file or none'}"] += 1
        print(f"{v} done", file=sys.stderr, flush=True)
    print("| Visual C++ | /GL | output | " + " | ".join(wibos) + " |\n|---|---|---|" + "---|" * len(wibos))
    for v, gl, what in dict.fromkeys(k[:3] for k in total):
        print(f"| {v} | {'yes' if gl else 'no'} | {what} | "
              + " | ".join(f"{good[v, gl, what, w]}/{total[v, gl, what, w]}" for w in wibos) + " |")
    print("\nWhat failed:" if why else "\nNothing failed.")
    for (v, gl, what, w, said), n in why.items():
        print(f"- {v}{' /GL' if gl else ''} {what}, {w}, {n} times: {said}")
    if other:
        print(f"\ncl.exe objects the same under {next(iter(wibos))} and {other[0]}: "
              + ", ".join(f"{k} {objects[k]}/{objects[k, 'n']}" for k in dict.fromkeys(k[0] for k in objects if isinstance(k, tuple))))


if __name__ == "__main__":
    main()
