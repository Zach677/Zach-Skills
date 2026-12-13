# Promo Video, Mockup, and Launch Tool Landscape

Pricing and availability snapshots below were gathered on **2026-12-11** from community posts and product pages. Always re-verify pricing and status before purchasing or adopting a tool.

**Rule:** Never present a `Candidate (unverified)` tool as proven. After hands-on testing on a real project, update its `Status` to `Verified` or `Rejected` with concrete findings.

## 1. Deterministic Code, Rendering, and Audio

| Tool | Role | Platform | Pricing (2026-12-11) | Status | Notes & Caveats |
| --- | --- | --- | --- | --- | --- |
| **Chrome CDP + HTML/CSS UI Twin + ffmpeg** | 1:1 faithful animated UI showcase with virtual clock | macOS / Cross-platform | Free | **Verified** | Proven end-to-end (`1080p60`, `yuv420p` `bt709`). Requires real screenshots for `ui-diff.png` and explicit BT.709 normalization. |
| **[demo-soundtrack](https://github.com/kubai087/demo-soundtrack)** | Procedural BGM (7 moods) + exact-frame UI SFX (`cues.json`, `--loop`) | Python (`numpy`) + ffmpeg | Free (MIT) | **Verified** | Zero audio samples; integrates cleanly via `uv run --with numpy`. Always human-listen for SFX gain balance before publishing. |
| **[Remotion](https://www.remotion.dev/)** | Programmatic React video composition | Code (React) | Free for individuals / teams <=3; paid company license above | **Candidate (unverified)** | Handy for wrapping real screen recordings with landing-page intros/outros; naive templates can feel slide-deck-like. |
| **[Motion Canvas](https://motioncanvas.io)** | TypeScript procedural animation with live preview | Code (TS) | Free (MIT) | **Candidate (unverified)** | Check upstream maintenance status (forks like Revideo exist). |
| **Theatre.js** | Web timeline / 3D animation choreography | Code (JS/Three.js) | Verify current license | **Candidate (unverified)** | Useful if adding interactive 3D camera/shader curves on top of frame stills. |
| **[Skillry Motion Skill](https://skillry.dev/motion-skill)** | Script-to-preset motion template library for agents | Agent workflow | Paid (subscription / lifetime) | **Candidate (unverified)** | Community feedback warns presets can look like generic AI style without custom palette/art direction. |

## 2. 3D Device Mockups and Showcase Framing (Especially iOS)

| Tool | Role | Platform | Pricing (2026-12-11) | Status | Notes & Caveats |
| --- | --- | --- | --- | --- | --- |
| **[AwesomePost](https://awesomepost.app/)** | 3D device demo video studio (Rotato alternative) | macOS 14.6+ (iOS planned) | Free Beta (TestFlight) | **Candidate (unverified)** | Praised for polish and fast turnaround (~10 min); MCP planned but not verified shipped. |
| **[Rotato](https://rotato.app)** | 3D device mockup images and animations | macOS / Web | One-time $79–$199 (Mac); ~$15/mo Web; free has watermark | **Candidate (unverified)** | Established tool, but multiple users report bugs and weak Apple Watch band modeling. |
| **[Ultramock](https://www.ultramock.io)** | Browser 3D mockup video tool with MCP | Web | Free (watermark); Pro $20/mo or $120/yr | **Candidate (unverified)** | Claims MCP integration; test export quality and watermark terms before paying. |
| **[Matte](https://matte.app)** | Native 3D device mockup video tool | macOS | Free (watermark); ~$8/mo+ or $199 buyout | **Candidate (unverified)** | Praised by some Rotato switchers; verify 3D asset licensing and stability before relying on it. |
| **[Skillry iPhone Duo Mockup](https://skillry.dev/iphone-duo-mockup)** | Foldable dual-screen 3D mockup video exporter (4K) | Web | Free (no signup/watermark claimed) | **Candidate (unverified)** | Niche tool for foldable / dual-screen adaptation demos. |
| **[shots.so](https://shots.so/)** | Screenshot framing, device mockups, and simple animations | Web / PWA | Freemium (~$10–$20/mo paid tiers) | **Candidate (unverified)** | Great for fast static social screenshots; verify export limits. |
| **Raylight / Mockup Center / LiveMock** | Web or Mac 3D showcase canvases | Web / Mac | Verify current pricing | **Candidate (unverified)** | Secondary alternatives to test only if primary tools fall short. |
| **Figma (`Artboard Mockups`, `Mockup Plugins`) / Apple USDZ models** | Static showcase frames and arbitrary-angle 3D hardware shots (e.g., Apple Watch) | Figma / macOS | Varies | **Candidate (unverified)** | Useful when needing custom static angles for hero images. |

## 3. Screen Recording and Auto-Zoom Tools

| Tool | Role | Platform | Pricing (2026-12-11) | Status | Notes & Caveats |
| --- | --- | --- | --- | --- | --- |
| **[recorder.select](https://recorder.select/)** | Open-source comparison matrix of 20+ Screen Studio alternatives | Web | Free (open source) | **Candidate (unverified)** | Useful starting index for comparing current macOS/cross-platform recorders. |
| **[Screen Studio](https://screen.studio)** | Auto-zoom, smooth cursor macOS screen recorder | macOS | ~$9/mo billed yearly ($108/yr) or $29/mo | **Candidate (unverified)** | Benchmark UI/motion quality; watch out for aggressive auto-zoom causing motion fatigue. |
| **[Recordly](https://recordly.dev)** | Open-source auto-zoom + motion-blur cursor recorder | macOS / Win / Linux | Free (AGPL-3.0) | **Candidate (unverified)** | Zero-cost option to try first; some users report stability rough edges compared to paid tools. |
| **[ScreenSage Pro](https://screensage.pro)** | Screen recorder supporting **simultaneous Mac + iPhone recording** | macOS | One-time purchase (~$79.9–$149) | **Candidate (unverified)** | Standout candidate when demonstrating cross-device Mac + iOS workflows together. |
| **[Screendrop](https://github.com/fayazara/Screendrop)** | Native screenshot + screen recording + self-hostable Loom alternative | macOS | Free (open source) | **Candidate (unverified)** | Lightweight open-source capture option. |
| **[Creavit Studio](https://creavit.studio) / [Canvid](https://www.canvid.com) / [ScreenCam](https://thescreen.cam/) / [borumi](https://borumi.com)** | Additional auto-zoom / device-framed recorders | macOS / Win / iOS | Paid ($45–$99 buyout or sub) | **Candidate (unverified)** | Evaluate via `recorder.select` only if primary options lack a needed feature. |

## 4. App Store Screenshots and ASO

| Tool | Role | Platform | Pricing (2026-12-11) | Status | Notes & Caveats |
| --- | --- | --- | --- | --- | --- |
| **[app-store-screenshots](https://github.com/ParthJadhav/app-store-screenshots)** | Agent skill generating Apple/Google Store screenshot decks + localization | Coding agents + Next.js | Free (open source) | **Candidate (unverified)** | High community interest; inspect exported top edges carefully (users reported occasional artifact circles). |
| **[Pixelmator Pro](https://www.apple.com/pixelmator-pro/)** | Native macOS editor with built-in App Screenshot templates | macOS | $49.99 buyout or Creator Studio sub | **Candidate (unverified)** | Reliable manual polish and template export on macOS. |
| **[Astro](https://tryastro.app) / OpenASO MCP** | App Store keyword tracking / Apple Ads popularity MCP | macOS / MCP | Astro ~$108/yr; OpenASO free OSS | **Candidate (unverified)** | Pair keyword ranking with actual per-country download/conversion data; always localize 100-char keyword fields natively. |

## 5. Curated Craft & Pacing Heuristics

- **Dwell & transition pacing**: Hold every UI state long enough for a reader to comfortably read one headline line; keep scene transitions around `0.6–0.8s` (tool defaults are often too fast; slowing one notch dramatically raises perceived polish).
- **Avoid dizzy auto-zoom**: Aggressive zoom-in/out whip-pans on raw screen recordings cause eye strain; prefer calm framing with deliberate focus shifts.
- **First 3 seconds rule**: Both X feeds and App Store previews autoplay silently; show the real core screen immediately at `t = 0.0`.
- **Pixel-diff close-ups**: For UI twins, spacing and type hierarchy drift faster than components; always inspect a 1:1 `ui-diff.png` before full capture.
- **Explore directions visually first**: For App Store screenshot sets, render 3–4 visual directions side-by-side and pick one before scaling to all screens and languages.
