<div align="center">

# mp4-to-html-video

**Deconstruct any motion-graphics MP4 into deterministic, frame-accurate HTML / CSS / SVG / Canvas web video code.**

**English** | [简体中文](./README.zh-CN.md)

</div>

---

An AI Agent Skill and zero-dependency toolkit to analyze, deconstruct, and frame-accurately replicate programmatic web videos — accepting either a raw video file (`.mp4` / `.mov` / `.mkv`) or a lightweight `.zip` **Video Agent Pack**, then rendering the recreated HTML video back to MP4 via headless Chrome (CDP) + FFmpeg.

## Best For

- Motion graphics (MG), kinetic typography, charts, and data visualizations
- Product UI / HUD animations and explainer videos
- 2D / 2.5D programmatic web animations (1:1 replication or template transfer onto a new topic)

## Features

- **Dual Input Support**: Auto-detects raw videos (`.mp4` / `.mov` / `.mkv`) or pre-packaged `.zip` Video Agent Packs (`BRIEF.md`, `MANIFEST.json`, `contact_sheet.jpg`, keyframes, and audio).
- **Forensic Video Deconstruction**: Extracts exact resolution, FPS, scene cuts, flash/blackout/fade markers, beat onset peaks, color palettes, contact sheets, and crisp scene keyframes via `video_pack.py` / `analyze_video.py`.
- **Deterministic Frame-by-Frame Rendering**: Drives headless Chrome via Chrome DevTools Protocol (`render_cdp.mjs`), invoking `window.renderAtFrame(frameIdx)` frame-by-frame and piping directly into FFmpeg with audio muxing.
- **Keyframe Self-Review Loop**: Previews representative frames per scene before full export to catch layout, compositing, typography, or mirroring issues early.

## Structure

```text
.
├── SKILL.md                      # Agent skill specification and 6-step workflow
├── references/
│   └── rendering-guide.md        # Sandbox Chrome flags, Canvas & beat-sync tips
└── scripts/
    ├── video_pack.py             # Package a raw video into a Video Agent Pack (.zip)
    ├── unpack_pack.py            # Safely unpack and inspect a Video Agent Pack
    ├── analyze_video.py          # Analyze a raw video into an unpacked directory
    └── render_cdp.mjs            # Deterministic frame-by-frame CDP renderer + FFmpeg muxer
```

## Installation

Clone this repository into your project's `.agents/skills/replicate-video` directory (or global skills directory):

```bash
git clone https://github.com/cybershanzhi/mp4-to-html-video.git .agents/skills/replicate-video
```

Or install via the skills CLI:

```bash
npx skills add cybershanzhi/mp4-to-html-video
```

## Requirements

- Python 3 (standard library only)
- Node.js (for `render_cdp.mjs`)
- `ffmpeg` / `ffprobe`
- Chrome / Chromium (for headless CDP frame rendering)
