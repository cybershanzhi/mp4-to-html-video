# replicate-video-skill

An AI Agent Skill and zero-dependency toolkit to analyze, deconstruct, and frame-accurately replicate any reference video — accepting either a raw video file (`.mp4` / `.mov` / `.mkv`) or a lightweight `.zip` **Video Agent Pack**.

一个面向 AI Agent 的通用视频复刻 Skill 与零依赖工具包：支持输入原始视频文件或轻量级 `.zip` 视频分析包（Video Agent Pack），完成镜头拆解、节拍分析、确定性逐帧渲染与自检闭环。

## Features / 核心特性

- **Dual Input Support / 双输入支持**: Auto-detects raw videos (`.mp4`/`.mov`/`.mkv`) or pre-packaged `.zip` Video Agent Packs (`BRIEF.md`, `MANIFEST.json`, `contact_sheet.jpg`, keyframes, audio).
- **Forensic Video Deconstruction / 视频深度拆解**: Extracts exact resolution, FPS, scene cuts, flash/blackout/fade markers, beat onset peaks, color palettes, contact sheets, and crisp scene keyframes via `video_pack.py` / `analyze_video.py`.
- **Deterministic CDP Rendering / 确定性逐帧渲染**: Drives headless Chrome via Chrome DevTools Protocol (`render_cdp.mjs`) to render frame-exact HTML/CSS/SVG/Canvas animations directly into FFmpeg with audio muxing.
- **Keyframe Self-Review Loop / 关键帧自检闭环**: Preview representative frames per scene before full export to catch layout, compositing, typography, or mirroring issues early.

## Structure / 目录结构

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

## Installation / 安装方式

Clone this repository into your project's `.agents/skills/replicate-video` directory (or global skills directory):

```bash
git clone https://github.com/zsghhw123-dot/replicate-video-skill.git .agents/skills/replicate-video
```

Or install via skills CLI (if using `npx skills`):

```bash
npx skills add zsghhw123-dot/replicate-video-skill
```

## Requirements / 环境依赖

- Python 3 (standard library only)
- Node.js (for `render_cdp.mjs`)
- `ffmpeg` / `ffprobe`
- Chrome / Chromium (for headless CDP frame rendering)
