---
name: product-promo-video
description: Create polished product launch and demo videos for macOS, iOS, and Web apps using 1:1 faithful Editorial UI Twins or real captures, deterministic virtual-clock rendering, synthesized soundtrack and interaction SFX, and mandatory visual QA gates. Use whenever building a launch video, demo reel, App Store preview, or selecting promo video and screenshot tooling across platforms.
---

# Product Promo Video

Build high-craft product demo and launch videos without inventing fake UI or relying on brittle manual screen recordings.

Core rule: **Every visible screen, control, state, and piece of copy must match the real shipping app.** Stylized motion graphics may animate the brand icon, typography, and real captures or 1:1 twins, never fabricated screens or nonexistent features.

## When to Use

- Making a launch or release video for X, Product Hunt, GitHub README, or a landing page (macOS, iOS, or Web).
- Choosing between a code-driven Editorial UI Twin, real recording + soundtrack scoring, or 3D mockup tooling for a specific platform.
- Planning App Store Preview videos or multi-direction App Store screenshot sets.

Do not use this skill when:

- The task is writing social launch copy only (use `write`).
- The task is designing or changing the real product UI itself (use `ui` or `interface-craft`).

## Hard Invariants

| Rule | Why |
| --- | --- |
| **1:1 real-product fidelity** | A rebuilt UI that is 95% right or invents fake controls looks fake in close-ups and misleads users. Read real source, color tokens, and screenshots first. |
| **Sanitized demo data only** | Never expose real emails, account names, API keys, host paths, or private customer data in frames or scripts. |
| **Silent-first 3-second hook** | Social feeds and App Store previews autoplay muted. Frame `t = 0.0` must open on real product value, never a blank screen or slow logo splash. |
| **Strict repo isolation** | Treat the target app repository as read-only. Write all video scripts, assets, frames, and MP4s into a dedicated scratch or output directory. |
| **Visual QA before full render** | Inspect a 1:1 real-vs-twin diff (`ui-diff.png`) and a 16-frame storyboard sheet (`contact-sheet.png`) before rendering 1,000+ frames. |
| **Verify delivery encoding** | Normalize output to `yuv420p` (`bt709` TV range), `-16 LUFS` `48 kHz` stereo AAC, exact target duration, and visually check frames extracted from the final MP4. |
| **Label unverified tools honestly** | Never recommend an untested external tool as proven. Check `Status` in `references/tool-landscape.md` and update it only after hands-on trials. |

## Workflow

```text
[1] Inspect real product assets (read-only)
      -> screenshots (light + dark), color tokens, icon SVGs, real copy, release notes

[2] Select platform track & output target
      -> read references/platforms.md (macOS / iOS Social / iOS App Store Preview / Web)
      -> default track: Editorial UI Twin (verified) or real capture + soundtrack scoring

[3] Design bar-aligned storyboard & timeline
      -> lock musical mood + BPM so total duration = exact N bars (clean --loop)
      -> give every beat enough dwell time to read one caption line; smooth 0.6-0.8s transitions

[4] Build deterministic scene + QA Pass #1
      -> follow references/pipeline-ui-twin.md
      -> expose window.DURATION, window.CUES, window.renderAt(t), window.demoReady, ?t= preview
      -> generate ui-diff.png + contact-sheet.png via Headless Chrome CDP
      -> inspect both images directly; fix every spacing, contrast, alignment, or copy defect

[5] Synthesize audio + render final MP4
      -> generate music.wav from exact cues.json via demo-soundtrack
      -> capture per selected platform track (60fps Chrome CDP for UI Twin / Web; real 30fps device/Simulator capture for App Store Preview) -> ffmpeg libx264 (yuv420p, bt709) + loudnorm AAC

[6] Post-render verification & honest gap report
      -> run ffprobe (resolution, fps, pix_fmt, color_space, duration, audio stream)
      -> extract 3-4 frames from the encoded MP4 and inspect visually
      -> confirm target app repo is untouched; note that audio playback needs human speaker check
```

## Choosing Between Tracks

1. **Editorial UI Twin (`Default`, `Verified`)**: Pixel-faithful HTML/CSS twin of the real app on an architectural studio stage, driven by a pure virtual clock (`renderAt(t)`) with subtle perspective, crisp cursor choreography, and exact-frame SFX. Best for macOS utilities, dashboards, developer tools, and close-up UI polish.
2. **Real Capture + Studio Frame + Soundtrack (`Candidate`)**: Record real app footage (essential for Metal/WebGL shaders, complex native gestures, or App Store Previews), optionally wrap in a clean frame/stage for social feeds, and score exact click moments with `demo-soundtrack`.
3. **Stylized Motion Graphics (`Use with caution`)**: Acceptable for brand/problem intro and outro cards only when paired with real UI screenshots or 1:1 twins. Never substitute fabricated UI components for real app screens.

## References

Load only the reference file needed for the current task:

- [references/pipeline-ui-twin.md](./references/pipeline-ui-twin.md): End-to-end verified technical recipe for virtual-clock HTML/CSS UI Twins, Headless Chrome CDP capture, `demo-soundtrack` audio synthesis, `ffmpeg` BT.709 encoding, and common rendering pitfalls.
- [references/platforms.md](./references/platforms.md): Platform adapters for **macOS** (verified), **iOS** (social promo vs strict App Store Preview rules + screenshot workflow), and **Web** (direct real-DOM capture).
- [references/tool-landscape.md](./references/tool-landscape.md): Curated external tools, pricing snapshots, community caveats, and practitioner pacing rules, strictly tagged `Verified` vs `Candidate (unverified)`.
