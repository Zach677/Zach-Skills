# Platform Adapters (macOS, iOS, Web)

Choose the adapter that matches both the **target platform** and the **distribution surface**. Keep `Verified` vs `Planned / Candidate` boundaries explicit until an adapter has completed a full production run.

## Platform Matrix

| Platform & Surface | Status | Recommended Primary Track | Aspect / Spec | Key Watchouts |
| --- | --- | --- | --- | --- |
| **macOS -> X / README / Web** | **Verified** | Editorial UI Twin (`pipeline-ui-twin.md`) or real screen capture + `demo-soundtrack` | `1920x1080` (`16:9`), `60fps`, `18–26s`, seamless loop | Match real Retina screenshots via `ui-diff.png`; align popover carets to the menu bar icon; never guess controls not in source. |
| **iOS -> X / Social Launch** | **Planned** | iPhone-framed Editorial UI Twin (1:1 diffed against Simulator / virtual iPhone screenshots) OR real Simulator/device capture placed inside an editorial HTML/Canvas stage + `demo-soundtrack` | `1920x1080` (`16:9` split: editorial copy left + framed iPhone right) or `1080x1920` (`9:16` mobile-first), `60fps`, `15–24s` | Respect Dynamic Island, home indicator, status bar (`9:41`), and real safe areas. Pair with `ui-diff.png` against real iOS screenshots so touch targets and SF typography stay authentic. |
| **iOS -> App Store Preview** | **Planned** | Real Simulator (`xcrun simctl io booted recordVideo`) or physical device capture + minimal subtitles/audio | Strict Apple App Store Connect specs: `15–30s`, `30fps`, exact per-device portrait/landscape resolution (verify current Apple spec table before export) | **Apple review rules differ sharply from X promos:** show real in-app footage only; do not wrap footage inside decorative 3D phone frames, floating hands, or marketing landing slides; front-load the core screen in the first 3 seconds (muted autoplay). |
| **Web -> X / Landing Page** | **Planned** | Direct real-DOM capture against local dev server (mounted inside a clean browser/editorial stage) + scripted interactions emitting `cues.json` + `demo-soundtrack` | `1920x1080` (`16:9`), `60fps`, `15–24s` | No need to rebuild a twin when the app is already HTML/CSS; use deterministic state/clock overrides or clean scripted steps, hide dev banners/toolbars, and sanitize mock data. |

## macOS Notes (`Verified`)

- Capture real Light and Dark Retina UI screenshots first (e.g., via isolated VM XCUITest or controlled local capture without hijacking the user's active screen).
- Read exact colorsets / design tokens and layout metrics directly from source (`Assets.xcassets`, theme structs, icon SVG layers).
- For menu bar apps, show a subtle macOS menu bar chrome at the top with the real monochrome status icon aligned directly over the popover caret.
- Keep camera perspective subtle (`perspective(1500px)`, 2–3 deg max tilt on transitions, flat and razor-sharp while reading numbers or settings).

## iOS Notes (`Planned — Pilot Checklist`)

When producing the first iOS launch package, separate the three deliverables cleanly instead of trying to force one asset to serve all three:

1. **X / Social Video (attention + clarity)**:
   - Use either an iPhone-framed HTML/CSS UI Twin (fast iteration, exact 60fps, easy Light/Dark sweep) or real Simulator / virtual iPhone screen recording (`xcrun simctl io booted recordVideo --codec=h264 ...`) composited onto an editorial stage with restrained caption copy and `demo-soundtrack`.
   - If testing a 3D device mockup tool from `tool-landscape.md` (e.g., AwesomePost, Matte, Ultramock, Skillry iPhone Duo), test on a 10-second sample first and verify pacing (override fast default transitions to `0.6–0.8s`).
2. **App Store Preview Video (conversion + Apple Review compliance)**:
   - Re-check current Apple App Store Connect Preview specifications (supported resolutions, codec, audio specs, 15–30s limit) before final export.
   - Start on the core value screen at `t = 0.0` (muted autoplay). Keep on-screen text minimal and native-looking; avoid third-party branding, prices, or time-sensitive claims.
3. **App Store Screenshots (static deck)**:
   - Explore 3–4 visual directions first (e.g., gallery wall, contact sheet, dark hero, clean editorial) on 1 hero screen before generating the full 5–6 screenshot set.
   - Once the layout is locked, generate localized versions per storefront rather than hand-rebuilding each language.
   - For ASO keyword fields (100-char limit per locale), research native search terms per language instead of literally translating English terms.

## Web Notes (`Planned — Pilot Checklist`)

- Prefer capturing the **real running web app** (served locally with deterministic fixture data) inside an editorial canvas wrapper rather than hand-cloning the DOM.
- Pause live clocks, analytics, WebSockets, and non-deterministic timers during capture so frames stay crisp and reproducible.
- Emit `cues.json` directly from the automation script's click/navigation timestamps so `demo-soundtrack` stays locked to exact UI response frames.
- For complex 3D perspective shots of a live web app, capture 2D stills per virtual-clock step and project onto a 3D plane (Three.js / CSS 3D) so 2D UI updates never drift from 3D camera motion.
