"""Repros for the PC project-file findings."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, "src")
from decompnet.consoles.pc import scratch
from decompnet.consoles.pc.scratch import Function

print("== 3. split_unit keeps the file's compiler but not its flags (/Oy-)")
root = Path(tempfile.mkdtemp()); v = "game"
(root / "config" / v).mkdir(parents=True); (root / "src" / "auto").mkdir(parents=True)
fn = lambda a, n: {"name": f"_func_{a:08X}", "addr": a, "offset": a - 0x400000, "size": n, "relocs": []}
(root / "config" / v / "functions.json").write_text(json.dumps(
    {"exe": "orig/game.exe", "units": {"text_00401000": [fn(0x401000, 16), fn(0x401010, 16)]}}))
(root / "src/auto/text_00401000.cpp").write_text("")
scratch.set_file_compiler(root, v, "src/auto/text_00401000.cpp", "MSVC/7.1", "MSVC/6.0")
scratch.set_file_flags(root, v, "src/auto/text_00401000.cpp", ["/Oy-"])
scratch.split_unit(root, v, "src/auto/text_00401000.cpp", "_func_00401010", "src/auto/text_00401010.cpp")
print("  compilers:", scratch.file_compilers(root, v))
print("  flags:    ", scratch.file_flags(root, v))

print("== 4. debug-info units whose names differ only in case (macOS/Windows: one file)")
fs = [Function(0x401000, 16, "_func_00401000"), Function(0x402000, 16, "_func_00402000")]
units = scratch._source_units(fs, None, {0x401000: "C:/game/Util.cpp", 0x402000: "f:/vc98/crt/src/util.c"})
print("  units:", list(units))

print("== 5. file_ranges of a debug-info unit whose functions aren't contiguous")
fs = [Function(0x401000, 16, "_func_00401000"), Function(0x402000, 16, "_func_00402000"),
      Function(0x450000, 16, "_func_00450000")]
units = scratch._source_units(fs, None, {0x401000: "game.cpp", 0x402000: "lib.cpp", 0x450000: "game.cpp"})
(root / "config" / v / "functions.json").write_text(json.dumps(
    {"exe": "orig/game.exe", "units": {u: [fn(f.addr, f.size) for f in fns] for u, fns in units.items()}}))
for s, spans in scratch.file_ranges(root, v).items():
    print(f"  {s}: {[(hex(a), hex(b)) for a, b in spans]}")
