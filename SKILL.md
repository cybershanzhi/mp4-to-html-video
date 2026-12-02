---
name: replicate-video
description: >-
  General-purpose methodology and zero-dependency toolkit to analyze, deconstruct, and
  frame-accurately replicate any reference video — accepting EITHER a raw video file (.mp4/.mov)
  OR a pre-packaged Video Agent Pack (.zip containing BRIEF.md, MANIFEST.json, contact_sheet.jpg,
  keyframes, and optional audio). Use whenever the user uploads or points to a video OR a video
  analysis zip pack and asks to replicate it, reverse-engineer its style/pacing, or adapt its
  template onto a new topic.
---

# Replicate Any Reference Video (Raw Video OR `.zip` Agent Pack)

This skill defines **how to think, deconstruct, architect, self-review, and render** when replicating an arbitrary reference video. It accepts **both raw videos and lightweight `.zip` Video Agent Packs**, and never locks you into any single video genre — you inspect the evidence first and choose the best technical strategy for that specific video.

## Core Workflow

### Step 1: Ingest Evidence (Auto-Detect `.zip` Pack vs. Raw Video)

Check what the user provided and take the matching fast path:

#### Path A: User provided a `.zip` Agent Pack (`*_agent_pack.zip` or `.zip`)
1. Safely unpack and inspect the archive using [unpack_pack.py](./scripts/unpack_pack.py):
   ```bash
   python3 .agents/skills/replicate-video/scripts/unpack_pack.py <input.zip> <work_dir>
   ```
2. If `MANIFEST.json` and `BRIEF.md` are present (standard **Video Agent Pack**):
   - **Read `BRIEF.md` first** (`read_file`) to get exact resolution, FPS, total frames, scene cut table, flash/blackout markers, and color palettes.
   - **Read `contact_sheet.jpg`** (`read_file`) to inspect every scene visually in one glance.
   - **Read `MANIFEST.json`** (and `audio/beats.json` if beat-synced) for machine-exact frame numbers and audio beat onset peaks.
   - **Selectively inspect `scenes/*.jpg`** via `read_file` whenever you need full-res clarity on small typography, UI/HUD labels, or character details.
   - Use `audio/audio.m4a` directly for muxing if present (no raw video needed!).
3. If it is a generic `.zip` (no `MANIFEST.json`):
   - If it contains a video file (`.mp4/.mov`), proceed with **Path B** on that video.
   - If it contains loose reference frames/assets/audio, inspect them directly with `read_file`.

#### Path B: User provided a Raw Video (`.mp4 / .mov / .mkv`)
1. Watch the reference video directly with `read_file` to understand overall motion, pacing, style, and audio rhythm.
2. Run [video_pack.py](./scripts/video_pack.py) to extract the complete forensic bundle (audio, exact cut/flash/blackout/fade timestamps, beat onset peaks, color palettes, contact sheet, and crisp scene keyframes) — or [analyze_video.py](./scripts/analyze_video.py) for an unpacked directory:
   ```bash
   python3 .agents/skills/replicate-video/scripts/video_pack.py <input.mp4> -o <analysis_dir>/agent_pack.zip
   python3 .agents/skills/replicate-video/scripts/unpack_pack.py <analysis_dir>/agent_pack.zip <analysis_dir>/unpacked
   ```
3. Read `BRIEF.md`, `contact_sheet.jpg`, `MANIFEST.json`, and 3–6 key full-res frames in `scenes/*.jpg` to lock down every detail.

### Step 2: Confirm Scope (Only What's Ambiguous)
Before investing build effort, clarify up to 2 points if the user hasn't already stated them:
1. **Goal**: Exact **1:1 replication** (same content & timing) OR **style/template transfer** onto a new topic/script?
2. **Audio**: Reuse the pack's `audio/audio.m4a` for exact beat-sync testing, OR replace with **royalty-free BGM / voiceover / SFX**? *(Note if the pack was created with `--no-audio`.)*

### Step 3: Reason About the Rendering Strategy (Don't Hardcode!)
Analyze what the reference video is *made of*, then choose the simplest architecture that matches its visual quality:

| What you observe in the reference | Recommended approach |
| :--- | :--- |
| **Motion graphics, UI animations, typography, charts, diagrams, 2D/2.5D worlds** | Deterministic HTML/CSS/SVG + Canvas 2D (prefer 2D math over heavy WebGL to stay fast and low-RAM), rendered via [render_cdp.mjs](./scripts/render_cdp.mjs). |
| **Articulated characters, icons, or props that move/bend/flip** | Unified programmatic SVG/Canvas vector sprites (consistent style, zero alpha-halo edges, true limb/pose animation; remember to un-mirror text when flipping `scaleX < 0`). |
| **Photorealistic backdrops, painterly textures, or rich static art** | Choose intelligently between procedural code (noise/lighting/shaders) or `image-generator` for opaque full-bleed backgrounds; avoid fragile chroma-keying around thin lines. |
| **Real footage / talking-head A-roll mixed with motion overlays** | Use native `<video>` frame-seeking (or HyperFrames / FFmpeg filtergraphs) + `faster-whisper` for word-level timestamps so lip-sync never drifts. |
| **Multi-track footage editing meant for manual fine-tuning** | Output an editable timeline (e.g. Editroom MCP) instead of baking everything into MP4. |

Write out a **frame-indexed scene table** locked to `MANIFEST.json` before coding: exact `[startFrame, endFrame]`, camera/layout keyframes, cut flash/blackout transitions, HUD/counter states, and foreground action.

### Step 4: Build a Deterministic Frame-Driven Project
Keep each video in its own clean folder (e.g. `ai产出/<video-slug>/`) with modular files (`data`, `sprites`/`assets`, `engine`, `renderer.html`).

Enforce **strict determinism**:
- Expose `window.__READY__ = true` once all images/fonts load.
- Expose `window.renderAtFrame(frameIdx)` that synchronously renders frame `frameIdx` purely as a function of `frameIdx` and `fps` — **never** rely on `Date.now()`, `performance.now()`, or `requestAnimationFrame`.
- Consult [rendering-guide.md](./references/rendering-guide.md) for sandbox Chrome flags, Canvas compositing gotchas, and beat-sync techniques.

### Step 5: Mandatory Keyframe Self-Review Loop
**Never** jump straight to rendering hundreds of frames blindly.
1. Render 1 representative frame per scene (~3–5 seconds) using `--preview-dir`:
   ```bash
   node .agents/skills/replicate-video/scripts/render_cdp.mjs \
     --html <project>/src/renderer.html \
     --preview-dir <project>/preview_frames \
     --frames 15,60,120,...
   ```
2. Stitch previews into a contact sheet and inspect BOTH the sheet and key full-resolution frames via `read_file` against the reference keyframes (`contact_sheet.jpg` / `scenes/*.jpg`).
3. Audit critically for:
   - Broken alpha/blend compositing or missing layers
   - Mirrored text inside horizontally flipped sprites (`scaleX < 0`)
   - Camera zoom revealing blank canvas edges
   - Text overflow, badge collisions, clipped labels, or low HUD contrast
   - Blank frames on looping animations
4. Fix all issues and re-verify previews until clean.

### Step 6: Full Export & End-to-End Verification
1. Render all frames directly into FFmpeg and mux audio using [render_cdp.mjs](./scripts/render_cdp.mjs):
   ```bash
   node .agents/skills/replicate-video/scripts/render_cdp.mjs \
     --html <project>/src/renderer.html \
     --out <project>/output.mp4 \
     --total <total_frames> \
     --fps <fps> \
     --width <w> --height <h> \
     --audio <unpacked_dir>/audio/audio.m4a
   ```
2. Verify container metadata (`width`, `height`, `fps`, `duration`, video+audio streams) with `ffprobe`.
3. **Watch the finished MP4 from start to finish using `read_file`** to confirm visual polish, beat sync, transition punch, and clean fade-out before delivering it to the user.
