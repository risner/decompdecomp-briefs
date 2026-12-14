#!/usr/bin/env python3
"""Convert a RetroReversing decompdecomp save (format 2 or 3) to n-delic's decompdecomp format (format 1).

Usage:
    python retro_save_to_main.py <retro_save_folder> <output_folder>

The script reads a Retro save folder (which may have decompdecomp.json, notes.json, verification.json)
and writes a new folder that main's saves.restore can open.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import sys
import time
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)

# Retro constants
RETRO_FORMATS = (2, 3)
RETRO_MANIFEST = "decompdecomp.json"
RETRO_NOTES_FILE = "notes.json"
RETRO_VERIFICATION_FILE = "verification.json"
RETRO_SIDE_FILES = {"notes": RETRO_NOTES_FILE, "verification": RETRO_VERIFICATION_FILE}

# Main constants
MAIN_FORMAT = 1
MAIN_MANIFEST = "decompdecomp.json"

# Keys that main's saves.py doesn't read (from retro's _manifest_from_rows)
RETRO_ONLY_KEYS = {
    "function_compilers",
    "verification",
    "global_types",
    "function_headers",
    "released",
    "project_folder",
    "knowledge_evidence",
    "global_descriptions",
    "source_folders",
    "recovered",
}

# Retro's private header prefixes
RETRO_PRIVATE_HEADERS = ("exact_match_", "local_source_")

# Retro's SET_ASIDE_META includes "verified_assembly" which main doesn't have
RETRO_SET_ASIDE_META = ("asm_code", "not_c", "asm_twin", "verified_assembly")
MAIN_SET_ASIDE_META = ("asm_code", "not_c", "asm_twin")


def read_retro_manifest(folder: Path) -> dict:
    """Read a Retro save's manifest, joining side files if present."""
    manifest_path = folder / RETRO_MANIFEST
    if not manifest_path.exists():
        raise FileNotFoundError(f"No {RETRO_MANIFEST} in {folder}")

    manifest_text = manifest_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)

    # Check format
    fmt = manifest.get("format")
    if fmt not in RETRO_FORMATS and fmt != 1:
        raise ValueError(f"Unexpected format {fmt} (expected 1, 2, or 3)")

    # If format 2 or 3, join side files
    if fmt in RETRO_FORMATS:
        for key, filename in RETRO_SIDE_FILES.items():
            side_path = folder / filename
            if side_path.exists():
                try:
                    manifest[key] = json.loads(side_path.read_text(encoding="utf-8"))
                    log.info(f"  Joined {filename} into manifest (key: {key})")
                except json.JSONDecodeError as e:
                    log.warning(f"  Failed to parse {filename}: {e}")
            else:
                log.warning(f"  Side file {filename} not found, using empty default")
                manifest[key] = [] if key == "notes" else {}

    return manifest


def convert_manifest(retro_manifest: dict, folder: Path) -> tuple[dict, dict]:
    """Convert a Retro manifest to main's format. Returns (main_manifest, stats)."""
    stats = {
        "dropped_keys": {},
        "layout_entries": 0,
        "gone_entries": 0,
        "private_headers": 0,
        "matched_functions": 0,
        "best_functions": 0,
        "notes": 0,
        "set_aside": 0,
        "priority": 0,
    }

    # Start with a copy
    main_manifest = dict(retro_manifest)

    # Force format 1
    main_manifest["format"] = MAIN_FORMAT

    # Drop keys main doesn't read
    for key in RETRO_ONLY_KEYS:
        if key in main_manifest:
            value = main_manifest.pop(key)
            count = len(value) if isinstance(value, (list, dict)) else 1
            stats["dropped_keys"][key] = count
            log.info(f"  Dropped key '{key}' ({count} entries)")

    # Handle layout entries - keep name, vram, size, status; check 'gone'
    layout = main_manifest.get("layout") or []
    new_layout = []
    for entry in layout:
        if entry.get("gone"):
            stats["gone_entries"] += 1
            log.info(f"  Skipping 'gone' layout entry: {entry.get('name')} at 0x{entry.get('vram', 0):X}")
            continue
        new_entry = {
            "name": entry["name"],
            "vram": entry["vram"],
            "size": entry["size"],
            "status": entry["status"],
        }
        new_layout.append(new_entry)
    stats["layout_entries"] = len(new_layout)
    main_manifest["layout"] = new_layout

    # Count private headers
    func_headers = retro_manifest.get("function_headers") or {}
    for name, unit in func_headers.items():
        if isinstance(unit, str) and unit.startswith(RETRO_PRIVATE_HEADERS):
            stats["private_headers"] += 1
    if stats["private_headers"]:
        log.info(f"  Found {stats['private_headers']} private headers (exact_match_/local_source_) - these will need their declarations folded into the shared header")

    # Count functions
    functions = main_manifest.get("functions") or {}
    for info in functions.values():
        if "matched_by" in info:
            stats["matched_functions"] += 1
        elif info.get("best_score") is not None:
            stats["best_functions"] += 1

    # Count notes
    notes = main_manifest.get("notes") or []
    stats["notes"] = len(notes)

    # Filter set_aside meta to only what main knows
    set_aside = main_manifest.get("set_aside") or []
    for item in set_aside:
        meta_keys = {k for k in item.keys() if k not in ("name", "vram")}
        for k in list(meta_keys):
            if k not in MAIN_SET_ASIDE_META:
                log.info(f"  Dropping set_aside meta key '{k}' from {item.get('name')}")
                item.pop(k, None)
    stats["set_aside"] = len(set_aside)

    # Priority
    priority = main_manifest.get("priority") or []
    stats["priority"] = len(priority)

    # Ensure required fields exist with defaults
    main_manifest.setdefault("saved_at", time.time())
    main_manifest.setdefault("revision", 1)
    main_manifest.setdefault("claim_order", "")
    main_manifest.setdefault("auto_compiler", None)
    main_manifest.setdefault("knowledge_auto", False)
    main_manifest.setdefault("instructions", "")
    main_manifest.setdefault("knowledge", [])
    main_manifest.setdefault("symbols", [])
    main_manifest.setdefault("compiler_ranges", [])
    main_manifest.setdefault("headers", {})

    return main_manifest, stats


def copy_source_folders(src_folder: Path, dst_folder: Path, stats: dict) -> None:
    """Copy src/, best/, include/ folders as they are."""
    for subfolder in ("src", "best", "include"):
        src = src_folder / subfolder
        dst = dst_folder / subfolder
        if src.exists():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            count = len(list(dst.glob("*.c"))) + len(list(dst.glob("*.h")))
            stats[f"{subfolder}_files"] = count
            log.info(f"  Copied {subfolder}/ ({count} files)")
        else:
            stats[f"{subfolder}_files"] = 0


def write_main_manifest(folder: Path, manifest: dict) -> None:
    """Write the main format manifest."""
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / MAIN_MANIFEST
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    log.info(f"  Wrote {MAIN_MANIFEST}")


def print_stats(stats: dict) -> None:
    """Print conversion statistics."""
    print("\n=== Conversion Summary ===")
    print(f"Layout entries kept:     {stats['layout_entries']}")
    print(f"Layout entries 'gone':   {stats['gone_entries']} (skipped)")
    print(f"Private headers:         {stats['private_headers']}")
    print(f"Matched functions:       {stats['matched_functions']}")
    print(f"Best attempt functions:  {stats['best_functions']}")
    print(f"Notes:                   {stats['notes']}")
    print(f"Set-aside functions:     {stats['set_aside']}")
    print(f"Priority entries:        {stats['priority']}")
    print(f"src/ files:              {stats.get('src_files', 0)}")
    print(f"best/ files:             {stats.get('best_files', 0)}")
    print(f"include/ files:          {stats.get('include_files', 0)}")
    if stats["dropped_keys"]:
        print("\nDropped Retro-only keys:")
        for key, count in stats["dropped_keys"].items():
            print(f"  {key}: {count} entries")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)

    retro_folder = Path(sys.argv[1]).expanduser().resolve()
    output_folder = Path(sys.argv[2]).expanduser().resolve()

    if not retro_folder.exists():
        log.error(f"Retro save folder not found: {retro_folder}")
        sys.exit(1)

    if output_folder.exists():
        log.error(f"Output folder already exists: {output_folder}")
        sys.exit(1)

    log.info(f"Reading Retro save from: {retro_folder}")
    retro_manifest = read_retro_manifest(retro_folder)
    log.info(f"  Format: {retro_manifest.get('format')}")
    log.info(f"  Title: {retro_manifest.get('title')}")
    log.info(f"  Platform: {retro_manifest.get('platform')}")

    log.info("Converting manifest...")
    main_manifest, stats = convert_manifest(retro_manifest, retro_folder)

    log.info(f"Writing main save to: {output_folder}")
    copy_source_folders(retro_folder, output_folder, stats)
    write_main_manifest(output_folder, main_manifest)

    print_stats(stats)
    log.info(f"\nDone! Main can now open: {output_folder}")


if __name__ == "__main__":
    main()