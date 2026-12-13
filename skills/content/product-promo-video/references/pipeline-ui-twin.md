# Pipeline: Deterministic Editorial UI Twin + Synthesized Soundtrack

Status: **Verified** (proven end-to-end on macOS with Headless Chrome CDP + `demo-soundtrack` + `ffmpeg`, producing `1920x1080@60fps` MP4 in ~65–80s per 20–24s cut).

## Prerequisites

- **Node.js 22+** (built-in `WebSocket` client; no Playwright or Puppeteer required).
- **Google Chrome or Chromium** (`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` on macOS, or set `CHROME`).
- **ffmpeg / ffprobe** (`brew install ffmpeg`).
- **uv** (`uv run --with numpy python3 ...`) or Python 3 with `numpy`.
- **Soundtrack generator**: [kubai087/demo-soundtrack](https://github.com/kubai087/demo-soundtrack) (MIT), cloned into a working directory outside the target app repo.

## 1. Scene Contract (`index.html`)

Build a self-contained `index.html` (copy static icons/images into `<output-dir>/assets/` so relative paths stay reliable) that obeys a pure virtual clock:

- `window.DURATION`: exact length in seconds, chosen as an exact multiple of 4-bar chord phrases for seamless `--loop`:
  - `soft` at `--bpm 80`: 1 bar = `3.0s`, 4 bars = `12.0s`, **8 bars = `24.0s`**.
  - `bright` at `--bpm 100`: 1 bar = `2.4s`, 4 bars = `9.6s`, **8 bars = `19.2s`**.
  - General formula: `seconds = bars * 4 * (60 / bpm)`.
- `window.CUES`: array of `{ t, type, pan?, gain? }` derived from the **same timeline constants** that drive visual animations.
  - Available `demo-soundtrack` SFX types: `click` (buttons), `tap` (cards/rows), `tick` (steppers/sequence items), `toggle` (switches/pills), `pop` (new badges/content), `swoosh-up` (panel open/theme sweep), `whoosh` (panel close), `thud` (drag drop/settle), `chime` (refresh/copy/save success), `error` (validation/friction cue).
- `window.renderAt(t)`: **pure deterministic function of `t`**. Never rely on `requestAnimationFrame`, `Date.now()`, CSS `@keyframes`, or `setTimeout` for state transitions. Compute every transform, opacity, scroll, spring curve, and DOM state directly from `t`.
- `window.demoReady`: Promise resolving once fonts and images finish loading.
- `?t=12.5` query param support: calls `window.renderAt(12.5)` automatically for quick browser inspection.

## 2. Fidelity and QA Pass (Mandatory Before Full Render)

Write `render-qa.mjs` using Chrome CDP (`--headless=new --remote-debugging-port=0 --hide-scrollbars --force-color-profile=srgb --allow-file-access-from-files`) to produce two diagnostic images:

1. **`ui-diff.png`**: Side-by-side 1:1 comparison of the real app screenshot (Light and Dark if applicable) next to the HTML/CSS twin at identical scale.
   - Check spacing, font weight, tabular digits (`font-variant-numeric: tabular-nums`), icon geometry, corner radii, shadow falloff, caret alignment, and border luminance.
   - Target <1–3% layout variance; a 95% match breaks down in close-ups.
2. **`contact-sheet.png`**: 4x4 grid of 16 labeled keyframes spanning `t = 0.0` to `DURATION - 0.5s`.
   - Inspect visually with an image reader before rendering video.
   - Check: Frame `0.0s` instant hook, zero clipped containers/shadows, zero orphan single-word headline wraps, high contrast in both light and dark modes, zero double-exposure muddiness at loop seam, zero fabricated controls or typos.

Fix every defect found and re-run `render-qa.mjs` until clean.

## 3. Audio Synthesis (`demo-soundtrack`)

Export `cues.json` from `window.CUES`, then run:

```sh
uv run --with numpy python3 <soundtrack-dir>/score.py \
  --seconds 24.0 \
  --mood soft \
  --bpm 80 \
  --cues <output-dir>/cues.json \
  --loop \
  --out <output-dir>/music.wav
```

Inspect available moods anytime with `score.py --list` (`soft`, `bright`, `warm`, `drive`, `dream`, `night`, `ambient`).

## 4. Frame-by-Frame Capture and BT.709 Mux (`render-video.mjs`)

Follow `demo-soundtrack/tools/make-video.mjs` raw WebSocket CDP pattern:

1. Set viewport via `Emulation.setDeviceMetricsOverride({ width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false })`.
2. For `f = 0 .. Math.round(DURATION * FPS) - 1`:
   - `await evaluate("window.renderAt(" + (f / FPS) + ")")`
   - `Page.captureScreenshot({ format: "jpeg", quality: 96, clip: { x: 0, y: 0, width: 1920, height: 1080, scale: 1 } })` (or PNG for razor-sharp UI hairlines if speed allows).
   - Pipe raw bytes to `ffmpeg -f image2pipe -framerate 60 -c:v mjpeg -i -`.
3. **Important color-range normalization**: Piping JPEG frames into `ffmpeg` defaults to full-range `yuvj420p`, which can wash out dark themes in Safari, QuickTime, and social transcoders. Explicitly normalize to standard TV-range BT.709 `yuv420p`:

```sh
ffmpeg -v error -y \
  -f image2pipe -framerate 60 -c:v mjpeg -i - \
  -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" \
  -c:v libx264 -preset slow -crf 17 \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -movflags +faststart silent.mp4
```

4. Mux video and audio with `-16 LUFS` loudness normalization:

```sh
ffmpeg -v error -y \
  -i silent.mp4 -i music.wav \
  -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 48000 -c:a aac -b:a 256k \
  -shortest -movflags +faststart final.mp4
```

## 5. Post-Render Verification

1. Verify container metadata and streams:

```sh
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,color_range,color_space,sample_rate \
  -of default=nw=1 final.mp4
```

Confirm: `width=1920`, `height=1080`, `r_frame_rate=60/1`, `pix_fmt=yuv420p`, `color_range=tv`, `color_space=bt709`, `codec_name=aac`, `sample_rate=48000`, and exact `duration`.
2. Extract 3–4 frames from `final.mp4` (`ffmpeg -ss <t> -i final.mp4 -frames:v 1 verify.png`) and inspect them visually to confirm zero encoder artifacts.
3. Explicitly note that headless verification checks audio stream integrity only; a human should play `final.mp4` with speakers on to judge SFX balance and loop seam.

## Known Pitfalls & Fixes

| Pitfall | Fix |
| --- | --- |
| White headlines dim inside CSS `clip-path` + `will-change` sweeps in Headless Chrome | Replace `clip-path` wipes with `overflow: hidden` wrapper curtains (`width` / `transform`). |
| Opacity crossfade at loop end creates muddy double exposure | Use a crisp directional curtain or iris wipe in the final `0.5–0.6s` back to the exact `t = 0.0` frame. |
| Hardcoded container heights clip taller Settings/Sheet views | Measure real DOM height at startup (`getBoundingClientRect`) and scale the stage gently when taller routes open. |
| System `SF Pro` font dependency | Rendering on macOS Chrome uses native SF Pro metrics; if porting to Linux CI, bundle fallback web fonts. |
| Cursor misses targets after scaling or resizing | Compute cursor target coordinates from live element centers rather than hand-guessed pixel offsets. |
