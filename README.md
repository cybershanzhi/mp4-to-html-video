# mp4-to-html-video

An AI Agent Skill and zero-dependency toolkit to deconstruct any motion-graphics / programmatic `.mp4` (or lightweight `.zip` Video Agent Pack) into **deterministic, frame-accurate HTML / CSS / SVG / Canvas web video code**, then render it back to MP4 via headless Chrome (CDP) + FFmpeg.

一个面向 AI Agent 的程序化网页视频复刻 Skill 与零依赖工具包：将任意动效 / MG / UI 演示类 MP4（或轻量级 `.zip` 视频分析包）逆向拆解为**确定性、帧级精准的 HTML / CSS / SVG / Canvas 网页视频代码**，并通过无头 Chrome（CDP）+ FFmpeg 逐帧渲染导出。

## Best For / 适用场景

- Motion graphics, kinetic typography, charts, data visualizations, UI/HUD animations, and 2D/2.5D programmatic worlds.
- 动效视频（MG 动画）、动态排版、数据图表、产品 UI 演示、2D/2.5D 程序化网页视频的 1:1 复刻或模板迁移。

## Features / 核心特性

- **Dual Input Support / 双输入支持**: Auto-detects raw videos (`.mp4`/`.mov`/`.mkv`) or pre-packaged `.zip` Video Agent Packs (`BRIEF.md`, `MANIFEST.json`, `contact_sheet.jpg`, keyframes, audio).
- **Forensic Video Deconstruction / 视频深度拆解**: Extracts exact resolution, FPS, scene cuts, flash/blackout/fade markers, beat onset peaks, color palettes, contact sheets, and crisp scene keyframes via `video_pack.py` / `analyze_video.py`.
- **Deterministic Frame-by-Frame HTML Rendering / 确定性逐帧渲染**: Drives headless Chrome via Chrome DevTools Protocol (`render_cdp.mjs`), calling `window.renderAtFrame(frameIdx)` frame-by-frame and piping directly into FFmpeg with audio muxing.
- **Keyframe Self-Review Loop / 关键帧自检闭环**: Previews representative frames per scene before full export to catch layout, compositing, typography, or mirroring issues early.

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
git clone https://github.com/cybershanzhi/mp4-to-html-video.git .agents/skills/replicate-video
```

Or install via skills CLI (if using `npx skills`):

```bash
npx skills add cybershanzhi/mp4-to-html-video
```

## Requirements / 环境依赖

- Python 3 (standard library only)
- Node.js (for `render_cdp.mjs`)
- `ffmpeg` / `ffprobe`
- Chrome / Chromium (for headless CDP frame rendering)
