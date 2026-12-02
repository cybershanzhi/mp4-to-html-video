<div align="center">

# mp4-to-html-video

**将任意动效类 MP4 视频逆向拆解为确定性、帧级精准的 HTML / CSS / SVG / Canvas 网页视频代码。**

[English](./README.md) | **简体中文**

</div>

---

一个面向 AI Agent 的程序化网页视频复刻 Skill 与零依赖工具包：支持输入原始视频文件（`.mp4` / `.mov` / `.mkv`）或轻量级 `.zip` **Video Agent Pack**，完成镜头拆解、节拍分析与确定性逐帧 HTML 编码，并通过无头 Chrome（CDP）+ FFmpeg 渲染导出 MP4。

## 适用场景

- 动效视频（MG 动画）、动态排版、数据图表与信息可视化
- 产品 UI / HUD 交互演示、概念解说类视频
- 2D / 2.5D 程序化网页视频的 1:1 复刻，或套用风格模板迁移到新主题

## 核心特性

- **双输入支持**：自动识别原始视频（`.mp4` / `.mov` / `.mkv`）或预打包的 `.zip` Video Agent Pack（含 `BRIEF.md`、`MANIFEST.json`、`contact_sheet.jpg`、关键帧及音频）。
- **视频深度拆解**：通过 `video_pack.py` / `analyze_video.py` 自动提取精确分辨率、帧率、镜头切点、闪白/黑场/淡入淡出标记、音频节拍峰值、主色调色板、缩略图总览表与高清关键帧。
- **确定性逐帧渲染**：通过 `render_cdp.mjs` 使用 Chrome DevTools Protocol 驱动无头 Chrome，按帧同步调用 `window.renderAtFrame(frameIdx)` 并直接推流给 FFmpeg 完成音视频混流。
- **关键帧自检闭环**：全量渲染前先抽取每幕代表帧预览对比，提前发现图层混合、文字镜像、排版溢出或画面裁切问题。

## 目录结构

```text
.
├── SKILL.md                      # Agent Skill 规范与 6 步核心工作流
├── references/
│   └── rendering-guide.md        # 沙箱 Chrome 参数、Canvas 合成与卡点渲染指南
└── scripts/
    ├── video_pack.py             # 将原始视频打包为轻量级 Video Agent Pack (.zip)
    ├── unpack_pack.py            # 安全解包并检查 Video Agent Pack
    ├── analyze_video.py          # 将原始视频拆解为未压缩分析目录
    └── render_cdp.mjs            # 确定性逐帧 CDP 渲染器 + FFmpeg 混流脚本
```

## 安装方式

将仓库克隆到项目的 `.agents/skills/replicate-video` 目录（或全局 skills 目录）：

```bash
git clone https://github.com/cybershanzhi/mp4-to-html-video.git .agents/skills/replicate-video
```

或通过 skills CLI 安装：

```bash
npx skills add cybershanzhi/mp4-to-html-video
```

## 环境依赖

- Python 3（仅使用标准库，零第三方依赖）
- Node.js（用于运行 `render_cdp.mjs`）
- `ffmpeg` / `ffprobe`
- Chrome / Chromium（用于无头 CDP 逐帧渲染）
