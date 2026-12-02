<div align="center">

# mp4-to-html-video

### Drop in any motion-graphics MP4. Get back deterministic, frame-accurate HTML video code.

**Skip manual After Effects keyframing and unpredictable AI video gacha — let your AI Agent "decompile" any motion-graphics video into clean, editable HTML / CSS / SVG / Canvas code rendered frame-for-frame.**

[简体中文](./README.md) | **English**

<br />

<img src="./assets/demo-comparison.gif" width="420" alt="Original MP4 vs AI-generated HTML web video replication comparison" />

<sub>👆 <b>Original Reference (MP4)</b> ｜ 👇 <b>Recreated purely in HTML/Canvas code by an AI Agent using this skill</b></sub>

</div>

---

## Why This Skill?

Found an awesome **animated map, data visualization, product UI demo, or motion-graphics explainer** you want to replicate or adapt into your own template? Until now, you had two painful options:

| Approach | The Catch |
| :--- | :--- |
| **Hand-rebuilding in AE / Premiere** | Counting frames, matching easing curves, syncing beats, and styling layouts takes hours or days — and changing the topic means starting over. |
| **Generative Video Models (Diffusion)** | Garbled text, warped UI, drifting timelines, zero precision — changing a single number means re-rolling the entire clip. |
| **`mp4-to-html-video` (Code-Level Replication)** | **Reverse-engineers the video into deterministic web code**: razor-sharp typography, exact cut & beat alignment, infinitely editable, and reusable across new topics in one prompt. |

---

## Key Value

- 🎯 **100% Deterministic, Frame-Exact Output**: Every frame is rendered by a pure function `window.renderAtFrame(frameIdx)` (zero reliance on wall-clock time or `requestAnimationFrame`), locking cuts, flashes, fades, and motion tightly to the original timing and audio beats.
- ✏️ **Editable Code as a Reusable Template**: Outputs modular HTML / CSS / SVG / Canvas source files. Swap copy, plug in new datasets, re-theme colors, or upscale to 4K / 60fps effortlessly.
- 🔍 **Built-in Forensic Deconstruction & Self-Review Loop**: Automatically extracts scene tables, beat onset peaks, color palettes, and crisp keyframes first; then enforces a fast preview contact-sheet audit before full export to catch text mirroring, clipping, or compositing bugs early.
- 📦 **Dual Input (Raw Video or Lightweight `.zip` Agent Pack)**: Feed your Agent a raw `.mp4`/`.mov`/`.mkv` directly, or pre-pack it into a tiny **Video Agent Pack (`.zip`)** to save upload bandwidth and context tokens.
- 🪶 **Zero Third-Party Python Dependencies**: Pure Python 3 standard library + FFmpeg for analysis, Node.js + headless Chrome (CDP) for rendering.

---

## Best For

- 🗺️ **Animated historical maps, geographic storytelling & route callouts** (like the demo above)
- 📊 **Motion graphics (MG), kinetic typography, charts & data visualizations**
- 💻 **Product launch demos, SaaS UI & HUD animations**
- ♻️ **Style & Template Transfer**: 1:1 replication OR lifting the exact pacing, transitions, and visual language of a reference video onto your own script and topic

---

## How It Works

```text
Raw MP4 / .zip Agent Pack
   │
   ▼  1. Forensic Deconstruction (video_pack.py / analyze_video.py)
      Extracts resolution, FPS, exact cuts, flash/blackout markers, beat peaks, palettes & keyframes
   │
   ▼  2. Rendering Strategy & Frame Table (SKILL.md)
      Picks the cleanest web stack (HTML/CSS/SVG + Canvas 2D) and locks a frame-indexed scene table
   │
   ▼  3. Deterministic Web Project Generation
      Exposes window.__READY__ and synchronous window.renderAtFrame(frameIdx)
   │
   ▼  4. Mandatory Keyframe Self-Review (render_cdp.mjs --preview-dir)
      Renders representative frames per scene in seconds to audit layout, blending & text before full run
   │
   ▼  5. Full Frame-by-Frame Export + Audio Muxing (CDP → FFmpeg)
      Pipes every rendered frame from headless Chrome directly into FFmpeg with synced audio
```

---

## Quick Start (30 Seconds)

### 1. Install the Skill

**Option A: Install via skills CLI**

```bash
npx skills add cybershanzhi/mp4-to-html-video
```

**Option B: Clone directly into your project's `.agents/skills/` folder**

```bash
git clone https://github.com/cybershanzhi/mp4-to-html-video.git .agents/skills/replicate-video
```

### 2. Prompt Your AI Agent

- **1:1 Replication:**
  > Use the `replicate-video` skill to replicate `./reference.mp4` 1:1 as deterministic HTML/Canvas code and export the rendered MP4.

- **Template Transfer onto a New Topic:**
  > Use the `replicate-video` skill to match the pacing, transitions, and visual style of `./reference.mp4`, adapted to my new topic and script.

- **Optional: Pre-package a large video into a lightweight `.zip` Video Agent Pack:**
  ```bash
  python3 .agents/skills/replicate-video/scripts/video_pack.py reference.mp4 -o agent_pack.zip
  ```

---

## Structure

```text
.
├── SKILL.md                      # Agent skill specification and 6-step workflow
├── assets/
│   └── demo-comparison.gif       # Original vs. AI web-code replication showcase GIF
├── references/
│   └── rendering-guide.md        # Sandbox Chrome flags, Canvas compositing & beat-sync tips
└── scripts/
    ├── video_pack.py             # Package a raw video into a lightweight Video Agent Pack (.zip)
    ├── unpack_pack.py            # Safely unpack and inspect a Video Agent Pack
    ├── analyze_video.py          # Deconstruct a raw video into an unpacked directory
    └── render_cdp.mjs            # Deterministic frame-by-frame CDP renderer + FFmpeg muxer
```

## Requirements

- **Python 3** (standard library only — no `pip install` needed)
- **Node.js** (for `render_cdp.mjs`)
- **FFmpeg / ffprobe** (for video deconstruction and MP4 muxing)
- **Chrome / Chromium** (for headless CDP frame-by-frame rendering)
