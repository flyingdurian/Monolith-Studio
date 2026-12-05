# ART-E / B07-r5 — window ambience + native-scale diagnostic

Canonical #4, art draft PR #6. Read Director #7432579943, Lead #7432654454, engineering commit 2caed07c99f1727072fa195a750b4635448eca94 docs/WORLD-SCALE-AMBIENCE.md and pilot/director_handoff.py VISUAL_PLAN. Acknowledge Director-reported dispatch #7432995368; no duplicate activation. Partial delivery under the plan's explicit deliver-valid-part provision. All motion rejection/creative/navigation gates remain binding; no changes to prior batches, engine or game, no expenses or commission.

## Exact private delivery

/Monolith Studio Art Deliveries/mon-art-003-b07-r5.zip; 21071162 bytes; SHA256 `771909155c2f011737f06cf013d681a0c00349e801920a6bfa27a3c906b3a650`; 34 declared members plus batch.json. Art-side ZIP CRC and all member SHA256/byte counts passed before and after upload/materialize; exact cmp passed. Review-only source batch, stage interactions, no scene.json, no automatic selection. Existing B02/B03/B04/B07-r1 archives CRC and declared member checks verified; archive hashes in source/source-archives.json and b07-r5-delivery.json. HQ original PNG SHA256 0fbd948c1c76f6c79046631d975b7ae93183d2631ae6c887d689195346558238; B02-r2 scene reference 4c6801d2e8137d43f4b0a7e0cb082a8d3e6bd6d04310d2def6f311b6a2785964. Original project personal noncommercial review/integration rights, owner ratification pending, no public binaries.

## Completed ambient part

Author-controlled decorative rain overlay, four manually traced unobstructed panes within native rect [862,0,200,163], z=1 above original base, below original furniture/props/actors. 83 deterministic individual periodic trajectories, varying length/alpha/width/slant and fall speed, supersampled stroke/tip painting and alpha mask. No live weather claim or workflow state. Original illustrated rain remains baked in HQ. Moving streaks supplement it; not a replacement entire weather scene or lighting/time-of-day variants.

Atlas exports/window-rain-atlas.png 2000x978 RGBA, SHA256 `cffcdc4dfddad93a6f1b8fedcda29fdc45d9bcf6201a484201f7104c52159b6f`, 60 distinct 200x163 cells, 10 columns x 6 rows, 100ms each, 6000ms loop, linear. Explicit frame rectangles in ambience.json; exact contract shape ambient_layers [{id,purpose,asset,rect,z,frames}], no scene.json/new schema assumption. First-frame export SHA256 `2418555132d838b42c7034f2d73b2e00027f06d0f6c361d065ec020c86757c91`, static reduced-motion proposal. Editable source/rain-trajectories.json + source/build.py, original background, glass mask, 1x/3x GIF and first-frame comparison. All 60 cells recovered exactly from atlas; transparent outer borders, no alpha outside mask; 797–1212 nonzero-alpha pixels/frame, max alpha 144. Periodic frame 60 equals frame 0 exactly, mean last-to-first alpha delta 0.931 vs mean other adjacent 0.911. Seam continuity numerical check not guarantee runtime perceptual quality. No actual browser review by Art. Existing baked rain stays visible; subtle additive effect, limited to four panes.

## Unmet independent character reauthoring gate

High-resolution B03 masters contain ample detail (visible originals ~1011/1013/476px tall). New direct Lanczos downsampling from B03, not enlarging B04, substantially sharper at intended world scale; exact identity preservation. Three diagnostic aligned RGBA PNGs and scale comparison included ONLY as source-derived scale evidence, not independently authored full-body replacement art. No full redraw tool available in current session; available raster tools can export/inspect but do not demonstrate independent high-fidelity drawing, and no use of unavailable image generation, paid services or new installs. No claim native reauthoring complete; Lead may independently assess whether direct original-master exports suffice as a temporary static alternative under Director direction.

- creative-director: 210 visible px, 180x224 canvas, anchor [90,220], position [650,505], scale 1. Diagnostic SHA256 `003edcbc850f95a1d62d4388e9edc034c69e4d70c45eca11403247bdb62ddb92`, exact source `15beb51190d96793442aa7964867495ee297b74205e1684c880997978c4346ed`.
- lead-developer: 210 visible px, 180x224 canvas, anchor [90,220], position [1410,520], scale 1. Diagnostic SHA256 `f1da7bd0b031520dfe31daea09ef8f5f4a9acb54aa2c56fbfd6a329fb6e417c8`, exact source `c358210b6b4aec32e47b3383ee8799f7d2de5cc9167e49cd532dd027fa18c1c1`.
- kapi: 100 visible px, 128x160 canvas, anchor [64,156], position [1110,535], scale 1. Diagnostic SHA256 `a4a9768bc853920b7fde95efd5d1465119698da55a017e93296414381206b4ae`, exact source `91a84fec15eb1bad00b11855f5b313152b6e8ac564259eac8454d03f14abacfc`.
Kapi roleless, 100px vs 95px original. Contact shadow proposals retain exact B07-r1 textures at independent 1.4/1.4/100:95 scales and positions above, anchor [64,20], depth foot y-1; no new ground clearance verification. Offline HQ proof omits ART-B/D overlay props (original environment only), not a runtime screenshot; prior interaction assets unmodified. No character motion or navigation; no new physical room modules.

Next action: Lead independently intake and review ambient candidate in isolated stationary actual runtime incl masking, seam, native readability, pause/reduced motion, and verify source-derived scale diagnostics separately; determine if alternative static source exports are useful without misrepresenting reauthoring gate. No Director decision required for technical review. Director notify Lead immediately; Lead owns sequence and future staffing. No merge/acceptance.

```monolith-handoff
{
  "version": "1.0",
  "plan": "MON-ART-003-handoff-2026-12-04-04",
  "action": "ART-E",
  "outcome": "delivered",
  "artifact": {
    "name": "mon-art-003-b07-r5.zip",
    "sha256": "771909155c2f011737f06cf013d681a0c00349e801920a6bfa27a3c906b3a650",
    "bytes": 21071162
  },
  "summary": "Partial ART-E delivery: original localized 60-frame window-rain ambient proof, 6s loop, editable trajectories and exact source/placement/atlas metadata. Direct B03 native-scale static diagnostics at 210/210/100 visible px are sharper than B04 enlargement, but independent full-body reauthoring gate remains unmet; diagnostics only, not selectable replacement sprites. Art-side byte-identical Library retrieval and member checks passed; independent Lead review pending."
}
```
