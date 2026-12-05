# ART-B / B07-r3 — approval desk document and interaction props

Canonical #4; draft art PR #6. Lead routing comment 7431382065 and CI follow-up 7431391889 reviewed. ART-A failed and independently verified; no gait repetition, no additional specialist commission. B05-r1/r2 hard rejected; r9/r10 and other motion candidates unaccepted. No motion or navigation activated.

## Private delivery
`/Monolith Studio Art Deliveries/mon-art-003-b07-r3.zip` — 10581303 bytes; SHA256 `526cb89d9bb66015b5af31978eeeb3c248e9371dd789fb66c99df9a7af12e2e7`; 27 declared files plus batch.json. Uploaded and materialized, byte-for-byte cmp and SHA256 matched; local ZIP CRC/member hashes passed. Source-only B07 revision; no cumulative scene.json, not automatically selectable. Prior B07-r1 grounding and r2 geometry remain unchanged.

| Asset (90x76 RGBA, linear) | SHA256 |
|---|---|
| exports/approval-desk-normal.png | `183304ef791be752c2bb8ff0bfc7c668588fb521ead542610cc558d16e524d9d` |
| exports/approval-desk-pending.png | `94847f230fd8cf4068eeffbc469c6a509ecaf9c609f07010d2554ca48a150976` |
| exports/approval-document-normal.png | `6db8b1867bfbbd4aa8c84c3de0ef11e21d3cb73156fbb96b8dd03ea448d043a6` |
| exports/approval-document-pending.png | `1e2a5e65cad7ea2fbfa654c65c4000509ac6c24db2b586ecabf5ec02028b2799` |

Normal tray manually masked from original HQ generation 858acade-5e53-4d05-a181-616a7dcd6b2c (source unchanged SHA256 0fbd948c1c76f6c79046631d975b7ae93183d2631ae6c887d689195346558238). Newly authored approval document uses sampled original folio paper texture, independent editable folder/page/tab/clip layers, perspective placement and contact shadow, original tray front lip over packet. Pending-review distinguished by raised packet and burgundy tab. Four transparent aligned PNGs; standalone documents are alternatives for reuse, not extra layers to stack on tray. No new generation, third-party assets or paid service. Native and 4x inspection, exact source, editable raster pieces and build/package scripts, props.json, manifest, checksums, provenance/rights included. Personal noncommercial review/integration; owner rights ratification pending. No public art binaries.

## Proposed placement/interaction
Native 1672x941 scene: rect [310,306,90,76], top-left anchor [0,0], fixed z=497 (one above existing director-desk-front z=496; Lead to validate actual ordering and actor crossing). Hotspot {role:"director",rect:[316,314,82,66]}, actor reference creative-director; only role present in actual hotspot object. Open existing work orders, no implicit approve/prompt action. Render exactly one tray state, normal by default; pending-review only if existing recorded workflow supports that condition. No simulated live review event; art does not decide state. props.json includes static layer/hotspot fragment, proposed state mapping separately, not a new renderer schema. Lead owns runtime state binding and test design. Source tray is already baked into base so overlays are fixed to this location, not freely movable replacement furniture.

Local validation: exact normal composite equals original HQ pixels; pending changes 1190 pixels solely in [329,314,387,347) native exclusive bounds; all four PNGs RGBA with transparent perimeter, common rect, no character changes. Native pending tab is small; inspect actual scale for clarity. No actual Lead intake CLI/browser, hit testing, depth or workflow selection tested by Art. No scene.json or production acceptance. 

Next: Lead independently intake archive, inspect native placement, actual recorded state binding, Director-role hotspot and depth, avoid duplicate layers and fabricated events; continue ENG-B per Lead-owned sequence. Art visual review remains separate. Director should immediately notify Lead of ART-B result per step 4 in comment 7431382065. No new commission, engine/game changes, self-merge, paid service or final acceptance. Activation: Director notify Lead; Lead owns next specialist handoff. Director decision: none for technical review.
