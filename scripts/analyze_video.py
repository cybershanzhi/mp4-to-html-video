#!/usr/bin/env python3
"""Universal reference video forensic analyzer.

Works on any MP4 video to support 1:1 replication or template extraction:
  1. Probes exact resolution, FPS, frame count, duration, and audio codec
  2. Extracts lossless audio track (ref_audio.m4a) when present
  3. Computes frame-by-frame pixel diff & mean brightness to detect exact beat cuts,
     white impact flashes, blackout intervals, and fades
  4. Saves timestamped sample frames and a labeled visual contact sheet

Usage:
  python3 analyze_video.py <input.mp4> <out_dir> [--diff-threshold 14] [--sheet-fps 1.5]
"""

import argparse
import json
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw


def probe_video(src):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", src
    ], text=True)
    return json.loads(out)


def main():
    ap = argparse.ArgumentParser(description="Analyze reference video beats, cuts, flashes, and frames.")
    ap.add_argument("input", help="Path to reference video file")
    ap.add_argument("out_dir", help="Output directory for audio, JSON metrics, and contact sheets")
    ap.add_argument("--diff-threshold", type=float, default=14.0, help="Frame-to-frame diff threshold for cut detection")
    ap.add_argument("--sheet-fps", type=float, default=1.5, help="Frames per second for overview contact sheet")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    meta = probe_video(args.input)
    vstream = next(s for s in meta["streams"] if s["codec_type"] == "video")
    num, den = map(int, vstream["r_frame_rate"].split("/"))
    fps = num / den
    duration = float(meta["format"]["duration"])
    print(f"Video: {vstream['width']}x{vstream['height']} @ {fps:.2f}fps, duration={duration:.3f}s")

    # 1. Extract lossless audio copy if present
    has_audio = any(s["codec_type"] == "audio" for s in meta["streams"])
    audio_out = os.path.join(args.out_dir, "ref_audio.m4a")
    if has_audio:
        subprocess.run([
            "ffmpeg", "-y", "-i", args.input, "-vn", "-c:a", "copy", audio_out, "-loglevel", "error"
        ], check=True)
        print(f"Audio -> {audio_out}")

    # 2. Downscaled full frame pass for exact frame-indexed cut/flash/blackout detection
    small_dir = os.path.join(args.out_dir, "_small_frames")
    os.makedirs(small_dir, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", args.input, "-vf", "scale=160:90",
        os.path.join(small_dir, "f_%05d.png"), "-loglevel", "error"
    ], check=True)

    files = sorted(f for f in os.listdir(small_dir) if f.endswith(".png"))
    prev = None
    cuts = []
    stats = []
    for idx, fn in enumerate(files):
        arr = np.asarray(Image.open(os.path.join(small_dir, fn)), dtype=np.float32)
        bright = float(arr.mean())
        diff = float(np.abs(arr - prev).mean()) if prev is not None else 0.0
        entry = {"frame": idx, "time": round(idx / fps, 3), "diff": round(diff, 2), "brightness": round(bright, 2)}
        stats.append(entry)
        if diff >= args.diff_threshold:
            cuts.append(entry)
        prev = arr

    # Cluster consecutive spike frames into single cut events
    scene_starts = []
    min_gap = max(4, int(fps * 0.2))
    for c in cuts:
        if not scene_starts or c["frame"] - scene_starts[-1]["frame"] > min_gap:
            scene_starts.append(c)

    report = {
        "width": vstream["width"],
        "height": vstream["height"],
        "fps": fps,
        "total_frames": len(files),
        "duration": duration,
        "has_audio": has_audio,
        "detected_cuts": scene_starts,
        "blackout_frames": [f["frame"] for f in stats if f["brightness"] < 8.0],
        "flash_frames": [f for f in stats if f["brightness"] > 95.0 and f["diff"] > 20.0],
    }
    report_path = os.path.join(args.out_dir, "timeline_analysis.json")
    with open(report_path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    print(f"Detected {len(scene_starts)} cuts -> {report_path}")
    for c in scene_starts:
        print(f"  frame {c['frame']:4d} ({c['time']:6.3f}s) | diff={c['diff']:6.2f} | bright={c['brightness']:6.2f}")

    # 3. Extract sampled full-res frames and assemble overview contact sheet
    sample_dir = os.path.join(args.out_dir, "sample_frames")
    os.makedirs(sample_dir, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", args.input, "-vf", f"fps={args.sheet_fps}",
        os.path.join(sample_dir, "s_%04d.jpg"), "-loglevel", "error"
    ], check=True)

    sfiles = sorted(f for f in os.listdir(sample_dir) if f.endswith(".jpg"))
    aspect = vstream["width"] / max(1, vstream["height"])
    tw = 480 if aspect >= 1.0 else 270
    th = int(round(tw / aspect))
    cols = 4 if aspect >= 1.0 else 5
    rows = max(1, (len(sfiles) + cols - 1) // cols)

    sheet = Image.new("RGB", (cols * tw, rows * th), (12, 12, 12))
    draw = ImageDraw.Draw(sheet)
    for i, fn in enumerate(sfiles):
        im = Image.open(os.path.join(sample_dir, fn)).resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        t_sec = i / args.sheet_fps
        draw.rectangle([x, y, x + 115, y + 22], fill=(0, 0, 0))
        draw.text((x + 6, y + 4), f"t={t_sec:05.2f}s", fill=(255, 255, 0))

    sheet_path = os.path.join(args.out_dir, "contact_sheet.jpg")
    sheet.save(sheet_path, quality=90)
    print(f"Contact sheet ({len(sfiles)} frames) -> {sheet_path}")


if __name__ == "__main__":
    main()
