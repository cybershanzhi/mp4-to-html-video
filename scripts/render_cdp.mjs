#!/usr/bin/env node
/**
 * Universal zero-dependency deterministic HTML/SVG/Canvas -> MP4 renderer
 * using Headless Chrome CDP pipe + FFmpeg (works offline inside sandboxed macOS).
 *
 * Page contract:
 *   - Sets `window.__READY__ = true` once all images/fonts are loaded
 *   - Exposes `window.renderAtFrame(frameIdx)` to synchronously paint frame `frameIdx`
 *
 * Usage:
 *   Fast preview snapshots:
 *     node render_cdp.mjs --html ./src/renderer.html --preview-dir ./preview --frames 0,30,60 [--width 1280] [--height 720]
 *
 *   Full MP4 render:
 *     node render_cdp.mjs --html ./src/renderer.html --out ./output.mp4 --total 300 --fps 30 [--audio ./ref_audio.m4a] [--width 1280] [--height 720] [--crf 18]
 */

import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k.startsWith('--')) {
      const key = k.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) args[key] = true;
      else { args[key] = next; i++; }
    }
  }
  return args;
}

const args = parseArgs(process.argv);
const HTML_PATH = path.resolve(args.html || './src/renderer.html');
const WIDTH = parseInt(args.width || '1280', 10);
const HEIGHT = parseInt(args.height || '720', 10);
const FPS = parseInt(args.fps || '30', 10);
const TOTAL = parseInt(args.total || '300', 10);
const CRF = String(args.crf || '18');
const CHROME_PATH = args.chrome || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

async function startChrome(url) {
  const userDataDir = `/tmp/chrome_cdp_render_${process.pid}`;
  fs.rmSync(userDataDir, { recursive: true, force: true });

  const proc = spawn(CHROME_PATH, [
    '--headless=new',
    '--disable-gpu',
    '--no-sandbox',
    '--allow-file-access-from-files',
    `--user-data-dir=${userDataDir}`,
    '--remote-debugging-pipe',
    `--window-size=${WIDTH},${HEIGHT}`,
    'about:blank'
  ], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });

  let buf = Buffer.alloc(0);
  let msgId = 1;
  const pending = new Map();

  proc.stdio[4].on('data', chunk => {
    buf = Buffer.concat([buf, chunk]);
    let idx;
    while ((idx = buf.indexOf(0)) !== -1) {
      const raw = buf.slice(0, idx).toString('utf8');
      buf = buf.slice(idx + 1);
      const msg = JSON.parse(raw);
      if (msg.id && pending.has(msg.id)) {
        const { resolve, reject } = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    }
  });

  function send(method, params = {}, sessionId) {
    return new Promise((resolve, reject) => {
      const id = msgId++;
      pending.set(id, { resolve, reject });
      const payload = sessionId ? { id, method, params, sessionId } : { id, method, params };
      proc.stdio[3].write(JSON.stringify(payload) + '\0');
    });
  }

  const { targetInfos } = await send('Target.getTargets');
  const pageTarget = targetInfos.find(t => t.type === 'page');
  const { sessionId } = await send('Target.attachToTarget', { targetId: pageTarget.targetId, flatten: true });
  await send('Emulation.setDeviceMetricsOverride', {
    width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false
  }, sessionId);
  await send('Page.navigate', { url }, sessionId);

  for (let i = 0; i < 150; i++) {
    const res = await send('Runtime.evaluate', { expression: 'window.__READY__ === true', returnByValue: true }, sessionId);
    if (res.result && res.result.value === true) break;
    await new Promise(r => setTimeout(r, 80));
  }

  return { proc, send, sessionId, userDataDir };
}

async function main() {
  const t0 = Date.now();
  const { proc, send, sessionId, userDataDir } = await startChrome('file://' + HTML_PATH);
  console.log(`Chrome CDP ready (${WIDTH}x${HEIGHT}) in ${Date.now() - t0}ms`);

  try {
    if (args['preview-dir']) {
      const outDir = path.resolve(args['preview-dir']);
      fs.mkdirSync(outDir, { recursive: true });
      const frameList = (args.frames || '0,30,60').split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));
      for (const f of frameList) {
        await send('Runtime.evaluate', { expression: `window.renderAtFrame(${f})` }, sessionId);
        const shot = await send('Page.captureScreenshot', { format: 'jpeg', quality: 92 }, sessionId);
        fs.writeFileSync(path.join(outDir, `frame_${String(f).padStart(4, '0')}.jpg`), Buffer.from(shot.data, 'base64'));
      }
      console.log(`Rendered ${frameList.length} preview frames -> ${outDir} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
    } else {
      const outMp4 = path.resolve(args.out || './output.mp4');
      const ffArgs = [
        '-y',
        '-f', 'image2pipe',
        '-vcodec', 'png',
        '-r', String(FPS),
        '-i', '-'
      ];
      if (args.audio) {
        ffArgs.push('-i', path.resolve(args.audio), '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'copy', '-shortest');
      }
      ffArgs.push('-c:v', 'libx264', '-preset', 'medium', '-crf', CRF, '-pix_fmt', 'yuv420p', outMp4);

      const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
      const ffDone = new Promise((resolve, reject) => {
        ff.on('close', code => code === 0 ? resolve() : reject(new Error(`ffmpeg exited ${code}`)));
      });

      for (let f = 0; f < TOTAL; f++) {
        await send('Runtime.evaluate', { expression: `window.renderAtFrame(${f})` }, sessionId);
        const shot = await send('Page.captureScreenshot', { format: 'png' }, sessionId);
        const pngBuf = Buffer.from(shot.data, 'base64');
        if (!ff.stdin.write(pngBuf)) {
          await new Promise(r => ff.stdin.once('drain', r));
        }
        if ((f + 1) % 100 === 0 || f === TOTAL - 1) {
          console.log(`Frame ${f + 1}/${TOTAL} (${(((f + 1) / TOTAL) * 100).toFixed(0)}%)`);
        }
      }
      ff.stdin.end();
      await ffDone;
      console.log(`Rendered MP4 -> ${outMp4} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
    }
  } finally {
    proc.kill();
    await new Promise(r => setTimeout(r, 150));
    try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
