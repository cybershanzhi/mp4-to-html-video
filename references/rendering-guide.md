# General Deterministic Video Rendering Reference

Universal technical notes applicable to any programmatic video replication task.

## 1. Deterministic Frame Contract
- Derive every position, opacity, easing, particle state, and text transition purely from `frameIdx` and `t = frameIdx / fps`.
- Never use `requestAnimationFrame`, `setInterval`, CSS animations relying on wall-clock time, or `Math.random()` (use a deterministic hash/PRNG seeded by index/coordinates so re-renders are identical).
- Wait for `document.fonts.ready` and all `Image.onload` promises before setting `window.__READY__ = true`.

## 2. Running Headless Chrome Inside Sandboxed Environments
- Use `--remote-debugging-pipe` (stdio fd 3/4) rather than `--remote-debugging-port` so no localhost network port binding is needed.
- Always pass an isolated writable `--user-data-dir=/tmp/...` and `--no-sandbox`; without `--user-data-dir`, macOS Chrome exits silently when its default profile directory is restricted.
- Pipe PNG buffers directly into `ffmpeg -f image2pipe -vcodec png -r <fps> -i -` to avoid writing hundreds of temporary image files to disk.

## 3. Common Compositing & Framing Pitfalls
- **Canvas blend modes & transparency:** Blend modes like `multiply` or `overlay` draw opaque textures across transparent pixels too, erasing layers underneath. Always clip first or mask afterward with `globalCompositeOperation = 'destination-in'`.
- **Camera zoom margins:** Whenever a scene zooms (`scale > 1.0`) or pans near edges, ensure background layers extend beyond the base viewport dimensions so black canvas voids never enter the frame.
- **HUD & caption contrast:** Add a subtle dark gradient scrim behind persistent headers/captions so text stays legible regardless of bright moving elements passing underneath.
- **Shared-border shapes:** If adjacent shapes are procedurally roughened/subdivided, canonicalize endpoint ordering before hashing midpoints so shared edges stay locked without gaps.

## 4. Beat-Sync Polish Patterns
- **Impact cut flash:** Many high-retention edits spike brightness on exact beat cuts (`alpha = intensity * Math.pow(1 - age / decayFrames, 2)` over 4–8 frames) paired with a brief damped camera micro-shake.
- **Climax drop:** A short pure-black tension beat (`0.3–0.6s`) featuring a single isolated high-contrast subject followed by a strong white flash makes beat drops feel dramatically punchier.
- **Key-word alignment:** For spoken/voiceover edits, align motion cues to the exact millisecond the keyword is spoken (`faster-whisper`), not the beginning of the sentence.

## 5. Visual Self-Review Checklist
Inspect preview frames side-by-side against reference frames before running full export:
- [ ] Every scene's layout, palette, and typography hierarchy match the reference intent
- [ ] Zero overlapping labels, clipped edge text, or unreadable low-contrast HUD
- [ ] Zero blank frames caused by looping animations or uninitialized assets
- [ ] All blend masks, drop shadows, and zoomed edges render cleanly
- [ ] Final MP4 watched end-to-end with `read_file` to verify audio-visual sync and fade-out
