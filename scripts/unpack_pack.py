#!/usr/bin/env python3
"""Safely unpack and inspect a Video Agent Pack (.zip) or generic asset archive.

Prevents zip-slip path traversal, checks whether the archive is a structured
Video Agent Pack (has MANIFEST.json + BRIEF.md), and prints an immediate
file map for the AI agent to read.

Usage:
  python3 unpack_pack.py <input.zip> <dest_dir>
"""

import argparse
import json
import os
import zipfile


def safe_extract(zf, dest_dir):
    dest_real = os.path.realpath(dest_dir)
    extracted = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        target = os.path.realpath(os.path.join(dest_real, info.filename))
        if not (target == dest_real or target.startswith(dest_real + os.sep)):
            raise ValueError(f"Unsafe zip entry blocked: {info.filename}")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with zf.open(info, "r") as src, open(target, "wb") as dst:
            dst.write(src.read())
        extracted.append(info.filename)
    return extracted


def main():
    ap = argparse.ArgumentParser(description="Safely unpack a Video Agent Pack (.zip) and summarize contents.")
    ap.add_argument("zip_path", help="Path to .zip pack")
    ap.add_argument("dest_dir", help="Destination directory for unpacked contents")
    args = ap.parse_args()

    os.makedirs(args.dest_dir, exist_ok=True)
    with zipfile.ZipFile(args.zip_path, "r") as zf:
        files = safe_extract(zf, args.dest_dir)

    manifest_path = os.path.join(args.dest_dir, "MANIFEST.json")
    brief_path = os.path.join(args.dest_dir, "BRIEF.md")
    sheet_path = os.path.join(args.dest_dir, "contact_sheet.jpg")

    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as fp:
            m = json.load(fp)
        v = m.get("video", {})
        a = m.get("audio", {})
        tr = m.get("transitions", {})
        print("=== STRUCTURED VIDEO AGENT PACK DETECTED ===")
        print(f"Source      : {m.get('source_filename')}")
        print(f"Specs       : {v.get('width')}x{v.get('height')} @ {v.get('fps')}fps, {v.get('total_frames')} frames ({v.get('duration')}s)")
        print(f"Scenes      : {tr.get('scene_count')} scenes | Blackouts: {len(tr.get('blackouts', []))} | Fade-out frame: {tr.get('fade_out_start_frame')}")
        print(f"Audio       : {os.path.join(args.dest_dir, a['included_file']) if a.get('included_file') else 'None (visual-only pack)'}")
        print(f"Beats JSON  : {os.path.join(args.dest_dir, a['beats_file']) if a.get('beats_file') else 'None'}")
        print(f"Read first  : {brief_path}")
        print(f"Overview img: {sheet_path}")
        print(f"Manifest    : {manifest_path}")
        print(f"Keyframes   : {len(m.get('files', {}).get('keyframes', []))} files in {os.path.join(args.dest_dir, 'scenes')}")
    else:
        print("=== GENERIC ZIP ARCHIVE UNPACKED (NOT A STANDARD AGENT PACK) ===")
        print(f"Extracted {len(files)} files into {args.dest_dir}:")
        for f in sorted(files)[:30]:
            print(f"  - {os.path.join(args.dest_dir, f)}")
        if len(files) > 30:
            print(f"  ... ({len(files) - 30} more)")


if __name__ == "__main__":
    main()
