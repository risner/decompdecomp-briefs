"""Regenerate decompdecomp's table of the function names dtk's signatures can give
(src/decompnet/consoles/gc_wii/dtklib.py), for the decomp-toolkit version pinned in
toolchains.toml.

Run it with the dtk source at hand (brief 57 used a clone of encounter/decomp-toolkit
at the pinned tag, v1.8.4):

    .venv/bin/python -I <path>/repro/dtk_signature_names.py <dtk source> [> table.py]

It prints the dict literal, four entries a line, to paste into the module under its
docstring. Keep the module's docstring in step with the pinned version.
"""
import re
import sys
from pathlib import Path

# the game's own functions, which __start's signature names the calls to: never set aside
EXCLUDED = {"main", "__init_user"}
# a name whose library isn't what its first yml says: exit is MSL's, reached through __start's signature
OVERRIDES = {"exit": "MSL"}
CONSTANTS = {"Nintendo's SDK": "SDK", "MetroTRK": "TRK", "Metrowerks MSL": "MSL",
             "the C++ runtime": "CPP", "the C runtime": "CRT"}
MSL_FILES = {"printf", "sprintf", "vprintf", "vsprintf", "vsnprintf", "__pformatter", "longlong2str",
             "__mod2u", "__FileWrite", "fwrite", "__fwrite", "__stdio_atexit", "__StringWrite",
             "__msl_runtime_constraint_violation_s", "memset"}


def library(stem: str) -> str:
    if stem.startswith("TRK") or stem.startswith("InitMetroTRK") or stem == "stateReady":
        return "MetroTRK"
    if stem in MSL_FILES:
        return "Metrowerks MSL"
    if re.match(r"__(init|fini)_cpp|__register|__unregister|__destroy_global_chain", stem):
        return "the C++ runtime"
    if stem in ("__start", "__init_registers", "__init_hardware", "__init_data"):
        return "the C runtime"
    return "Nintendo's SDK"


def parse_variants(path: Path) -> list[dict]:
    variants, cur, section = [], {"symbols": [], "relocations": []}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 0 and stripped.startswith("- symbol:"):
            cur = {"symbols": [], "relocations": []}
            variants.append(cur)
            section = None
        elif indent == 2 and stripped.endswith(":"):
            section = stripped[:-1]
        elif indent == 2 and stripped.startswith("- "):
            key, _, value = stripped[2:].partition(":")
            cur[section].append({key: value.strip()})
        elif indent >= 4 and section:
            key, _, value = stripped.partition(":")
            cur[section][-1][key] = value.strip()
    return variants


def main(dtk: Path) -> None:
    own, seen = {}, {}  # name -> yml file: where it is the primary, where it first turns up
    for path in sorted((dtk / "assets/signatures").glob("*.yml")):
        for v in parse_variants(path):
            for s in v["symbols"]:
                if s.get("kind") == "Function" and s.get("name"):
                    if s["name"] == path.stem:
                        own[s["name"]] = path.name
                    seen.setdefault(s["name"], path.name)
    src = (dtk / "src/analysis/signatures.rs").read_text(encoding="utf-8")
    for m in re.finditer(r'\("([^"]+)",\s*(?:\n\s*)?include_str!\("([^"]+)"\)', src):
        own[m.group(1)] = Path(m.group(2)).name  # the entries SIGNATURES/POST check by name
    names = {}
    for name in sorted(set(own) | set(seen)):
        if name in EXCLUDED:
            continue
        which = library(Path(own.get(name) or seen[name]).stem)
        names[name] = OVERRIDES.get(name, CONSTANTS[which])
    print(f"# {len(names)} names")
    print("SIGNATURES = {")
    items = list(names.items())
    for at in range(0, len(items), 4):
        print("    " + " ".join(f'"{n}": {v},' for n, v in items[at:at + 4]))
    print("}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
