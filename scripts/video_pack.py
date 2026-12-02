#!/usr/bin/env python3
"""Video-to-Agent-Pack Forensic Packager (video_pack.py)

Compresses ANY video into a tiny, self-contained `.zip` Agent Pack containing
every structured signal an AI agent needs to replicate or style-transfer it:
  - MANIFEST.json     : Exact container specs, cut list, flash/blackout/fade frames,
                        audio beat onsets, per-scene dominant color palettes
  - BRIEF.md          : Concise agent-ready Markdown report (read this FIRST!)
  - contact_sheet.jpg : Timestamped visual overview of all detected scenes
  - scenes/*.jpg      : Crisp representative keyframes (mid-scene + climax/blackout)
  - audio/audio.m4a   : Optional audio track (lossless copy or compact 96k AAC)
  - audio/beats.json  : Detected audio energy peaks / beat timestamps

Zero external Python packages beyond numpy + Pillow + system ffmpeg/ffprobe.

Usage:
  python3 video_pack.py <input_video> [-o output_pack.zip] [--no-audio]
                        [--diff-threshold 14] [--max-width 1280] [--jpg-quality 82]
"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import wave
import zipfile
import numpy as np
from PIL import Image, ImageDraw


def probe_video(src):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", src
    ], text=True)
    return json.loads(out)


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def extract_palette(img, k=4):
    """Extract top dominant non-near-black colors using fast quantized histogram."""
    small = img.resize((96, 54), Image.BILINEAR)
    arr = np.asarray(small, dtype=np.uint8).reshape(-1, 3)
    # Quantize to 16-level buckets (4 bits per channel)
    q = (arr // 24) * 24 + 12
    # Filter out very dark background pixels if colorful pixels exist
    bright_mask = arr.max(axis=1) > 38
    sample = q[bright_mask] if bright_mask.sum() > 80 else q
    colors, counts = np.unique(sample, axis=0, return_counts=True)
    order = np.argsort(-counts)
    picked = []
    for idx in order:
        c = colors[idx]
        # Ensure minimum perceptual distance from already picked swatches
        if all(np.linalg.norm(c.astype(float) - p.astype(float)) > 48 for p in picked):
            picked.append(c)
            if len(picked) >= k:
                break
    return [rgb_to_hex(c) for c in picked]


def detect_audio_beats(src, work_dir, fps):
    """Extract mono 16kHz PCM via ffmpeg and detect rhythmic energy peaks (zero librosa needed)."""
    wav_path = os.path.join(work_dir, "_mono.wav")
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
            "-f", "wav", wav_path, "-loglevel", "error"
        ], check=True)
    except subprocess.CalledProcessError:
        return {"has_audio": False, "peaks": []}

    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if len(samples) < sr * 0.2:
        return {"has_audio": False, "peaks": []}

    # Compute hop-aligned RMS energy envelope (hop = 1 video frame)
    hop = max(128, int(round(sr / fps)))
    win = hop * 2
    n_hops = max(1, (len(samples) - win) // hop)
    rms = np.zeros(n_hops, dtype=np.float32)
    for i in range(n_hops):
        seg = samples[i * hop : i * hop + win]
        rms[i] = float(np.sqrt(np.mean(seg * seg) + 1e-10))

    # Positive onset flux (sudden energy jumps = drum hits / impacts)
    flux = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
    thresh = float(np.mean(flux) + 1.35 * np.std(flux))
    min_gap_frames = max(4, int(round(fps * 0.22)))

    peaks = []
    last_i = -min_gap_frames
    for i in range(1, len(flux) - 1):
        if flux[i] > thresh and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]:
            if i - last_i >= min_gap_frames:
                peaks.append({
                    "frame": i,
                    "time": round(i / fps, 3),
                    "strength": round(float(flux[i] / (thresh + 1e-6)), 2)
                })
                last_i = i

    return {
        "has_audio": True,
        "sample_rate": sr,
        "duration": round(len(samples) / sr, 3),
        "mean_rms": round(float(rms.mean()), 4),
        "peak_count": len(peaks),
        "peaks": peaks[:80]
    }


def package_video(
    input_path,
    output_zip,
    include_audio=True,
    audio_bitrate="96k",
    diff_threshold=14.0,
    max_width=1280,
    jpg_quality=82,
    max_scenes_frames=28,
    progress_cb=None
):
    """Run full forensic extraction and build a compact `.zip` Agent Pack.
    Returns summary dict (manifest + file sizes + compression ratio).
    """
    def notify(pct, msg):
        if progress_cb:
            progress_cb(pct, msg)

    input_path = os.path.abspath(input_path)
    output_zip = os.path.abspath(output_zip)
    os.makedirs(os.path.dirname(output_zip), exist_ok=True)
    orig_size = os.path.getsize(input_path)

    notify(5, "正在读取视频元数据 (ffprobe)...")
    meta = probe_video(input_path)
    vstream = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    if not vstream:
        raise ValueError("输入文件不包含视频流")

    width = int(vstream["width"])
    height = int(vstream["height"])
    num, den = map(int, vstream["r_frame_rate"].split("/"))
    fps = num / den
    duration = float(meta["format"]["duration"])
    has_audio = any(s["codec_type"] == "audio" for s in meta["streams"])

    work_dir = tempfile.mkdtemp(prefix="video_agent_pack_")
    try:
        pack_root = os.path.join(work_dir, "pack")
        scenes_dir = os.path.join(pack_root, "scenes")
        audio_dir = os.path.join(pack_root, "audio")
        os.makedirs(scenes_dir, exist_ok=True)
        os.makedirs(audio_dir, exist_ok=True)

        # 1. Downscaled full frame scan for exact frame-by-frame cuts, flashes, blackouts, fades
        notify(15, "正在逐帧扫描切镜点、白闪与黑屏区间...")
        small_dir = os.path.join(work_dir, "_small")
        os.makedirs(small_dir, exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-i", input_path, "-vf", "scale=160:-2",
            os.path.join(small_dir, "f_%06d.png"), "-loglevel", "error"
        ], check=True)

        small_files = sorted(f for f in os.listdir(small_dir) if f.endswith(".png"))
        total_frames = len(small_files)
        prev = None
        frame_stats = []
        raw_cuts = []

        for idx, fn in enumerate(small_files):
            arr = np.asarray(Image.open(os.path.join(small_dir, fn)), dtype=np.float32)
            bright = float(arr.mean())
            diff = float(np.abs(arr - prev).mean()) if prev is not None else 0.0
            st = {"frame": idx, "time": round(idx / fps, 3), "diff": round(diff, 2), "brightness": round(bright, 2)}
            frame_stats.append(st)
            if idx > 0 and diff >= diff_threshold:
                raw_cuts.append(st)
            prev = arr

        # Cluster nearby cut spikes into distinct scene boundaries
        min_gap = max(5, int(round(fps * 0.25)))
        cut_starts = [0]
        cut_events = []
        for c in raw_cuts:
            if c["frame"] - cut_starts[-1] >= min_gap and c["frame"] < total_frames - 2:
                cut_starts.append(c["frame"])
                cut_events.append(c)

        # Also detect distinct blackout runs (brightness < 8.0 for >= 4 consecutive frames)
        blackouts = []
        in_blk, blk_start = False, 0
        for st in frame_stats:
            if st["brightness"] < 8.0:
                if not in_blk:
                    in_blk, blk_start = True, st["frame"]
            else:
                if in_blk and st["frame"] - blk_start >= 4:
                    blackouts.append({"start_frame": blk_start, "end_frame": st["frame"] - 1,
                                      "start_time": round(blk_start / fps, 3), "end_time": round((st["frame"] - 1) / fps, 3)})
                in_blk = False
        if in_blk and total_frames - blk_start >= 4:
            blackouts.append({"start_frame": blk_start, "end_frame": total_frames - 1,
                              "start_time": round(blk_start / fps, 3), "end_time": round((total_frames - 1) / fps, 3)})

        # Detect fade-out at end (monotonic brightness drop into near-black)
        fade_out_start = None
        if total_frames > 15 and frame_stats[-1]["brightness"] < 5.0:
            i = total_frames - 1
            while i > 0 and frame_stats[i - 1]["brightness"] >= frame_stats[i]["brightness"] - 0.5 and frame_stats[i]["brightness"] < 35.0:
                i -= 1
            if total_frames - i >= 5:
                fade_out_start = i

        # Insert blackout mid-transitions into cut list if they weren't caught by diff threshold
        for blk in blackouts:
            if blk["start_frame"] > 10 and blk["end_frame"] < total_frames - 10:
                if all(abs(blk["start_frame"] - cs) > min_gap for cs in cut_starts):
                    cut_starts.append(blk["start_frame"])
        cut_starts = sorted(set(cut_starts))

        # Build scene segments
        scenes = []
        for i, sf in enumerate(cut_starts):
            ef = (cut_starts[i + 1] - 1) if i + 1 < len(cut_starts) else total_frames - 1
            seg_stats = frame_stats[sf : ef + 1]
            peak_bright = max(s["brightness"] for s in seg_stats) if seg_stats else 0
            min_bright = min(s["brightness"] for s in seg_stats) if seg_stats else 0
            start_bright = seg_stats[0]["brightness"] if seg_stats else 0
            is_blackout = (sum(s["brightness"] for s in seg_stats) / max(1, len(seg_stats))) < 10.0
            has_flash = (i > 0) and (start_bright > 68.0) and (seg_stats[0]["diff"] > 20.0)
            flash_intensity = round(min(1.0, max(0.0, (start_bright - 55.0) / 155.0)), 2) if has_flash else 0.0

            # Pick smart representative keyframe(s): 60% into scene (after cut flash settles)
            # For long scenes (>2.5s), capture two frames (30% and 75%) to show motion progression!
            seg_dur = (ef - sf + 1) / fps
            sample_frames = []
            if is_blackout:
                sample_frames.append(sf + (ef - sf) // 2)
            elif seg_dur >= 2.6:
                sample_frames.append(min(ef, sf + max(6, int((ef - sf) * 0.30))))
                sample_frames.append(min(ef, sf + int((ef - sf) * 0.78)))
            else:
                sample_frames.append(min(ef, sf + max(5, int((ef - sf) * 0.58))))

            scenes.append({
                "scene_id": f"S{i + 1:02d}",
                "start_frame": sf,
                "end_frame": ef,
                "start_time": round(sf / fps, 3),
                "end_time": round(ef / fps, 3),
                "duration": round(seg_dur, 3),
                "is_blackout": is_blackout,
                "cut_flash": flash_intensity,
                "peak_brightness": round(peak_bright, 1),
                "min_brightness": round(min_bright, 1),
                "sample_frames": sample_frames,
                "keyframes": [],
                "palette": []
            })

        # If a long continuous video had very few cuts (< 4), add uniform samples so agent sees progression
        if len(scenes) < 4 and total_frames > 30:
            step = max(1, total_frames // 12)
            extra = [min(total_frames - 1, k * step) for k in range(12)]
            scenes[0]["sample_frames"] = sorted(set(scenes[0]["sample_frames"] + extra))

        # Cap total extracted keyframes so pack stays lightweight
        all_targets = []
        for sc in scenes:
            for f in sc["sample_frames"]:
                all_targets.append((sc, f))
        if len(all_targets) > max_scenes_frames:
            idxs = np.linspace(0, len(all_targets) - 1, max_scenes_frames, dtype=int)
            keep = set(int(k) for k in idxs)
            all_targets = [all_targets[k] for k in range(len(all_targets)) if k in keep]

        # 2. Extract crisp capped-width JPEG keyframes for selected frames
        notify(45, f"正在提取 {len(all_targets)} 张高清场景关键帧与色板...")
        scale_filter = f"scale='min({max_width},iw)':-2"
        extracted_items = []
        for idx, (sc, fnum) in enumerate(all_targets):
            ts = fnum / fps
            fname = f"{sc['scene_id']}_f{fnum:04d}.jpg"
            fpath = os.path.join(scenes_dir, fname)
            subprocess.run([
                "ffmpeg", "-y", "-ss", f"{ts:.4f}", "-i", input_path,
                "-frames:v", "1", "-vf", scale_filter, "-q:v", "3",
                fpath, "-loglevel", "error"
            ], check=True)
            if os.path.exists(fpath):
                im = Image.open(fpath).convert("RGB")
                # Re-save with exact requested JPEG quality & optimize for compact zip
                im.save(fpath, "JPEG", quality=jpg_quality, optimize=True)
                sc["keyframes"].append(f"scenes/{fname}")
                if not sc["palette"]:
                    sc["palette"] = extract_palette(im, k=4)
                extracted_items.append((sc["scene_id"], fnum, ts, im))

        # 3. Build labeled contact_sheet.jpg overview
        notify(65, "正在拼装带帧号与时间戳的分镜总览图...")
        aspect = width / max(1, height)
        tw = 420 if aspect >= 1.0 else 240
        th = max(120, int(round(tw / aspect)))
        cols = 4 if aspect >= 1.0 else 5
        rows = max(1, (len(extracted_items) + cols - 1) // cols)
        sheet = Image.new("RGB", (cols * tw, rows * th), (12, 12, 14))
        draw = ImageDraw.Draw(sheet)
        for i, (sid, fnum, ts, im) in enumerate(extracted_items):
            thumb = im.resize((tw, th), Image.LANCZOS)
            x, y = (i % cols) * tw, (i // cols) * th
            sheet.paste(thumb, (x, y))
            label = f"{sid} | f{fnum} ({ts:05.2f}s)"
            draw.rectangle([x, y, x + 158, y + 22], fill=(0, 0, 0))
            draw.text((x + 6, y + 4), label, fill=(255, 230, 80))
        sheet.save(os.path.join(pack_root, "contact_sheet.jpg"), "JPEG", quality=86, optimize=True)

        # 4. Audio beat detection & optional audio extraction
        beats_info = {"has_audio": False, "peaks": []}
        audio_rel = None
        if has_audio:
            notify(78, "正在分析音频节拍能量峰值并提取音轨...")
            beats_info = detect_audio_beats(input_path, work_dir, fps)
            with open(os.path.join(audio_dir, "beats.json"), "w", encoding="utf-8") as fp:
                json.dump(beats_info, fp, ensure_ascii=False, indent=2)

            if include_audio:
                audio_out = os.path.join(audio_dir, "audio.m4a")
                # If source audio bitrate is small (<128k), stream-copy losslessly; else transcode compact AAC
                astream = next(s for s in meta["streams"] if s["codec_type"] == "audio")
                src_abr = int(astream.get("bit_rate", 0) or 0)
                if astream.get("codec_name") == "aac" and 0 < src_abr <= 130000:
                    cmd = ["ffmpeg", "-y", "-i", input_path, "-vn", "-c:a", "copy", audio_out, "-loglevel", "error"]
                else:
                    cmd = ["ffmpeg", "-y", "-i", input_path, "-vn", "-c:a", "aac", "-b:a", audio_bitrate, audio_out, "-loglevel", "error"]
                subprocess.run(cmd, check=True)
                audio_rel = "audio/audio.m4a"

        # 5. Write MANIFEST.json
        notify(88, "正在生成 MANIFEST.json 与 BRIEF.md 分析报告...")
        manifest = {
            "pack_version": "1.0",
            "source_filename": os.path.basename(input_path),
            "video": {
                "width": width,
                "height": height,
                "fps": round(fps, 3),
                "total_frames": total_frames,
                "duration": round(duration, 3),
                "aspect_ratio": f"{width}:{height}",
                "orientation": "landscape" if width >= height else "portrait",
                "original_size_bytes": orig_size
            },
            "audio": {
                "present": has_audio,
                "included_file": audio_rel,
                "beats_file": "audio/beats.json" if has_audio else None,
                "beat_peak_count": len(beats_info.get("peaks", []))
            },
            "transitions": {
                "scene_count": len(scenes),
                "blackouts": blackouts,
                "fade_out_start_frame": fade_out_start
            },
            "files": {
                "brief": "BRIEF.md",
                "contact_sheet": "contact_sheet.jpg",
                "keyframes": [k for sc in scenes for k in sc["keyframes"]]
            },
            "scenes": [
                {k: v for k, v in sc.items() if k != "sample_frames"}
                for sc in scenes
            ]
        }
        with open(os.path.join(pack_root, "MANIFEST.json"), "w", encoding="utf-8") as fp:
            json.dump(manifest, fp, ensure_ascii=False, indent=2)

        # 6. Write Agent-friendly BRIEF.md (designed to be read first!)
        lines = [
            f"# Video Agent Pack: `{os.path.basename(input_path)}`",
            "",
            "> 本压缩包由 `video_pack.py` 从原视频本地提取，已包含 AI Agent 复刻或二创所需的全部帧级时间轴、高清关键帧、色板与音轨材料，无需重新上传原始大视频。",
            "",
            "## 1. 视频规格与文件清单",
            f"- **分辨率 / 方向**：`{width} × {height}`（{'横屏' if width >= height else '竖屏'}）",
            f"- **帧率 / 总帧数 / 时长**：`{fps:.2f} fps` · `{total_frames} 帧` · `{duration:.2f} s`",
            f"- **检测分镜数**：`{len(scenes)}` 段 | **纯黑屏区间**：`{len(blackouts)}` 段 | **结尾淡出起始帧**：`{fade_out_start if fade_out_start is not None else '无'}`",
            f"- **音频文件**：`{audio_rel or '未打包音轨（纯视觉包）'}` | **节拍峰值数**：`{len(beats_info.get('peaks', []))}`（详见 `audio/beats.json`）",
            "- **推荐 Agent 阅读顺序**：`BRIEF.md` → `contact_sheet.jpg` → `MANIFEST.json` → 按需精读 `scenes/*.jpg`",
            "",
            "## 2. 精确到帧的分镜总表",
            "",
            "| 镜头 | 帧区间 | 时间区间 (s) | 时长 | 切镜特征 | 主色板 | 关键帧文件 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
        ]
        for sc in scenes:
            tags = []
            if sc["is_blackout"]:
                tags.append("纯黑屏")
            if sc["cut_flash"] > 0:
                tags.append(f"白闪({sc['cut_flash']})")
            tag_str = " / ".join(tags) if tags else "常规切镜"
            pal_str = " ".join(f"`{c}`" for c in sc["palette"][:3]) if sc["palette"] else "-"
            kf_str = ", ".join(f"`{k}`" for k in sc["keyframes"]) if sc["keyframes"] else "-"
            lines.append(
                f"| **{sc['scene_id']}** | `{sc['start_frame']}–{sc['end_frame']}` | "
                f"`{sc['start_time']:.2f}–{sc['end_time']:.2f}` | {sc['duration']:.2f}s | "
                f"{tag_str} | {pal_str} | {kf_str} |"
            )

        if blackouts:
            lines += ["", "## 3. 黑屏区间", ""]
            for b in blackouts:
                lines.append(f"- 帧 `{b['start_frame']}–{b['end_frame']}`（`{b['start_time']:.2f}s – {b['end_time']:.2f}s`）")

        with open(os.path.join(pack_root, "BRIEF.md"), "w", encoding="utf-8") as fp:
            fp.write("\n".join(lines) + "\n")

        # 7. Create final .zip archive
        notify(94, "正在打包生成最终 .zip 压缩包...")
        with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for root, _, files in os.walk(pack_root):
                for fn in sorted(files):
                    abs_p = os.path.join(root, fn)
                    rel_p = os.path.relpath(abs_p, pack_root)
                    # Store already-compressed jpg/m4a efficiently
                    zf.write(abs_p, rel_p)

        zip_size = os.path.getsize(output_zip)
        ratio = (1.0 - zip_size / max(1, orig_size)) * 100.0
        notify(100, "打包完成！")

        return {
            "output_zip": output_zip,
            "original_size_bytes": orig_size,
            "pack_size_bytes": zip_size,
            "compression_saved_pct": round(ratio, 1),
            "manifest": manifest
        }
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="Package any video into a compact AI Agent replication zip pack.")
    ap.add_argument("input", help="Path to source video (.mp4 / .mov / .mkv)")
    ap.add_argument("-o", "--output", help="Output .zip file path (default: <name>_agent_pack.zip)")
    ap.add_argument("--no-audio", action="store_true", help="Omit audio file for smallest possible pack")
    ap.add_argument("--audio-bitrate", default="96k", help="AAC bitrate if transcoding audio (default: 96k)")
    ap.add_argument("--diff-threshold", type=float, default=14.0, help="Scene cut diff sensitivity (default: 14.0)")
    ap.add_argument("--max-width", type=int, default=1280, help="Max keyframe width in pixels (default: 1280)")
    ap.add_argument("--jpg-quality", type=int, default=82, help="JPEG quality 1-95 (default: 82)")
    ap.add_argument("--max-frames", type=int, default=28, help="Max extracted keyframes (default: 28)")
    args = ap.parse_args()

    if not args.output:
        stem = os.path.splitext(os.path.basename(args.input))[0]
        args.output = os.path.join(os.path.dirname(os.path.abspath(args.input)), f"{stem}_agent_pack.zip")

    res = package_video(
        input_path=args.input,
        output_zip=args.output,
        include_audio=not args.no_audio,
        audio_bitrate=args.audio_bitrate,
        diff_threshold=args.diff_threshold,
        max_width=args.max_width,
        jpg_quality=args.jpg_quality,
        max_scenes_frames=args.max_frames,
        progress_cb=lambda pct, msg: print(f"[{pct:3d}%] {msg}")
    )
    print(
        f"\nDONE! {res['output_zip']}\n"
        f"  原视频: {res['original_size_bytes'] / 1048576:.2f} MB -> "
        f"材料包: {res['pack_size_bytes'] / 1048576:.2f} MB (体积减少 {res['compression_saved_pct']}%)\n"
        f"  检测镜头: {res['manifest']['transitions']['scene_count']} 段 | "
        f"关键帧: {len(res['manifest']['files']['keyframes'])} 张 | "
        f"节拍峰: {res['manifest']['audio']['beat_peak_count']} 个"
    )


if __name__ == "__main__":
    main()
