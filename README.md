<div align="center">

# mp4-to-html-video

### 丢进去一条动效视频，吐出来一套可逐帧渲染的 HTML 网页代码。

**不用 AE 手搓关键帧，也不用抽卡式 AI 视频生成——让你的 AI Agent 把任意动效 MP4「反编译」成 100% 确定性、可二次编辑的 HTML / CSS / SVG / Canvas 网页视频。**

**简体中文** | [English](./README.en.md)

<br />

<img src="./assets/demo-comparison.gif" width="420" alt="原片 MP4 与 AI 网页代码复刻效果对比" />

<sub>👆 <b>原片（MP4）</b> ｜ 👇 <b>AI Agent 基于本 Skill 自动编写的纯网页代码逐帧渲染结果</b></sub>

</div>

---

## 为什么做这个 Skill？

看到一条惊艳的**历史地图推演、数据可视化、产品 UI 动效或 MG 解说视频**，想复刻它的节奏与视觉质感，甚至套成自己的内容模板？过去通常只有两条路，而且都很痛苦：

| 方案 | 常见痛点 |
| :--- | :--- |
| **手动用 AE / PR 复刻** | 扒镜头、量时间轴、抠文字排版、对齐鼓点，动辄熬夜一两天；换个选题几乎重做。 |
| **AI 视频模型抽卡生成** | 汉字乱码、图表错乱、镜头漂移、时间轴不可控；改一个数字就得整段重新抽卡。 |
| **`mp4-to-html-video`（代码级复刻）** | **把视频逆向成确定性网页代码**：文字锐利、镜头卡点精确到帧、万物皆可改、一套代码无限复用到新选题。 |

---

## 核心价值

- 🎯 **帧级确定性，零漂移零抽卡**：核心渲染函数 `window.renderAtFrame(frameIdx)` 完全由帧号驱动（绝不依赖系统时钟或 `requestAnimationFrame`），切点、闪白、黑场、文字动画与音频节拍精确对齐。
- ✏️ **代码即资产，一句话换皮复用**：输出的是干净模块化的 HTML / CSS / SVG / Canvas 工程。改文案、换数据、调配色、直接升 4K / 60fps 渲染，动动嘴皮子就行。
- 🔍 **自带「视频法医拆解 + 关键帧自检」闭环**：先自动提取镜头表、节拍峰值、主色调色板与高清关键帧；编码完成后强制先抽帧拼图自查，提前拦截文字镜像、遮挡穿帮、排版溢出，拒绝盲渲。
- 📦 **双输入支持（原始视频 / 轻量 `.zip` 分析包）**：既可直接丢给 Agent 一个 `.mp4`/`.mov`/`.mkv`，也可先用本地脚本打包成几 MB 的 **Video Agent Pack (`.zip`)**，大幅节省上下文与传输体积。
- 🪶 **极简零第三方 Python 依赖**：核心分析脚本仅依赖 Python 3 标准库 + FFmpeg，渲染端仅需 Node.js + Chrome（CDP）。

---

## 最适合哪些视频？

- 🗺️ **历史地图 / 地理推演 / 路线动画**（如顶部展示案例）
- 📊 **MG 动效、动态排版、数据图表与信息可视化**
- 💻 **产品发布演示、SaaS UI / HUD 交互动效**
- ♻️ **爆款模板迁移**：1:1 复刻原片，或直接抽取原片的剪辑节奏与美术体系，替换成你自己的主题与脚本

---

## 工作流一览

```text
原始 MP4 / .zip 分析包
   │
   ▼  1. 视频深度拆解 (video_pack.py / analyze_video.py)
      提取分辨率、FPS、精确切点、闪白/黑场、音频节拍峰值、调色板与场景关键帧
   │
   ▼  2. 架构选型与帧表锁定 (SKILL.md)
      按画面构成选择最佳前端方案（HTML/CSS/SVG + Canvas 2D），输出帧索引分镜表
   │
   ▼  3. 确定性网页代码生成
      实现 window.__READY__ 与同步函数 window.renderAtFrame(frameIdx)
   │
   ▼  4. 关键帧自检闭环 (render_cdp.mjs --preview-dir)
      仅需几秒抽取各幕代表帧拼图对比原片，修复所有构图、混合模式与文字问题
   │
   ▼  5. 全量逐帧渲染 + 音画混流 (CDP → FFmpeg)
      无头 Chrome 逐帧同步出图直推 FFmpeg 编码并混入音轨，输出成品 MP4
```

---

## 30 秒快速开始

### 1. 安装 Skill

**方式一：通过 skills CLI 一键安装**

```bash
npx skills add cybershanzhi/mp4-to-html-video
```

**方式二：直接克隆到项目的 `.agents/skills/` 目录**

```bash
git clone https://github.com/cybershanzhi/mp4-to-html-video.git .agents/skills/replicate-video
```

### 2. 直接对你的 AI Agent 说话

- **1:1 复刻一条动效视频：**
  > 请使用 `replicate-video` skill，把 `./reference.mp4` 1:1 复刻成确定性 HTML 网页视频并导出 MP4。

- **扒下爆款模板，换成你的新主题：**
  > 请使用 `replicate-video` skill，复刻 `./reference.mp4` 的镜头节奏、配色和动效风格，但把内容替换成「我的新选题 / 新数据」。

- **可选：先把大视频压缩成轻量级 Video Agent Pack（`.zip`）再交给 Agent：**
  ```bash
  python3 .agents/skills/replicate-video/scripts/video_pack.py reference.mp4 -o agent_pack.zip
  ```

---

## 目录结构

```text
.
├── SKILL.md                      # Agent Skill 规范与 6 步核心工作流
├── assets/
│   └── demo-comparison.gif       # 原片与 AI 网页代码复刻效果对比动图
├── references/
│   └── rendering-guide.md        # 沙箱 Chrome 参数、Canvas 合成与卡点渲染避坑指南
└── scripts/
    ├── video_pack.py             # 将原始视频打包为轻量级 Video Agent Pack (.zip)
    ├── unpack_pack.py            # 安全解包并检查 Video Agent Pack
    ├── analyze_video.py          # 将原始视频拆解为未压缩分析目录
    └── render_cdp.mjs            # 确定性逐帧 CDP 渲染器 + FFmpeg 音画混流脚本
```

## 环境依赖

- **Python 3**（仅使用标准库，无需 `pip install`）
- **Node.js**（用于运行 `render_cdp.mjs`）
- **FFmpeg / ffprobe**（用于视频拆解、帧提取与 MP4 封装）
- **Chrome / Chromium**（用于无头 CDP 同步逐帧渲染）
