# Proposed asset contract (not approved)

| Style | Native asset proposal | Display | Animation | Environment |
|---|---|---|---|---|
| A | 96x128 RGBA cells; compare 64x96 and 128x160 | nearest, 1x/2x integer | 8–12 authored frames, 80–150 ms each | 1920x1080 logical target; establish native pixel grid |
| B | 512x768 or 768x1024 full-body illustrations | linear, test 256–384 px screen height | expression swaps; optional separate eye/mouth layers | 1920x1080+ clean illustrated backgrounds, optional parallax |
| C | 96x128 or 128x160 minis; portraits 512x768+ | pixel nearest or painted linear | 8–12 frame idle/work proof and expression swaps | 1920x1080 logical scene, independent occlusion/foreground/light layers |

Straight-alpha sRGB PNG. Preserve canvas, trim offsets, frame order/durations, loop/state, origin and baseline, visual bounds, independent interaction hitbox, layer/depth, provenance, rights and SHA256. Current static A frames anchor x=48,y=124 (4 px bottom padding). Review camera, texture filtering, load and memory performance, edge contamination on varied backgrounds, jitter, occlusion, and hitbox scale. Independent Lead Developer review requested on issue #3; not yet confirmed. No engine edits.
