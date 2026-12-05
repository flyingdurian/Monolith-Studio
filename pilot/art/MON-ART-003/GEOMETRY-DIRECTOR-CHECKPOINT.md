# MON-ART-003 — B07-r2 geometry / B05-r8 Director blink

Canonical issue #4, draft PR #6. Latest Lead receipt 7427521933 and CI follow-up 7427527665 reviewed. Prior B06-r3/B05-r7/B07-r1 registry receipts verified; nine portraits, fixed shadows, static-only runtime and 55 tests passed. No B05 motion active. Direction C approved as direction only. Binding hard rejection B05-r1/r2 preserved; all other motion review-only. No production acceptance or merge.

Private full-resolution assets in /Monolith Studio Art Deliveries/. Both archives uploaded, listed, retrieved, byte-compared and SHA256-verified by Art; member hashes checked. Independent Lead receipt pending. Rights personal noncommercial review/integration; owner ratification pending. No private art binaries in public repository.

## mon-art-003-b07-r2

Archive mon-art-003-b07-r2.zip, 3397269 bytes, SHA256 `1539c5faf28f26b6b1bfe63e6bfb084a6d9f30c8ed94668eb4bf2c663b28d39d`, 10 declared files + batch.json. Geometry-only source delivery: manually authored floor and furniture footprints, four conservative walkable polygons, 18 connected nodes and 18 bidirectional edges.

## mon-art-003-b05-r8

Archive mon-art-003-b05-r8.zip, 3124436 bytes, SHA256 `f0b16c06e4c8af2a62d5a6f4dde6235b998439438af898a6b8cd730139d5266d`, 22 declared files + batch.json. Isolated Director blink, four distinct 128x160 RGBA cells; exact B04 neutral and alpha; 2400 ms.

### B07-r2 geometry

Native 1672x941, exact B02-r2 scene SHA256 4c6801d2e8137d43f4b0a7e0cb082a8d3e6bd6d04310d2def6f311b6a2785964; exact B04-r1 feet reference. Source floor and 19 manually traced obstacle floor polygons in source/floor-obstacle-polygons.json. Conservative axis-aligned half-foot envelope [43,12] px at 100% scale, further enclosed by anisotropic sqrt(2) buffer. Derived walkable union excludes buffered obstacle footprints and boundary. Four simple polygons (95/95/95/26 vertices), 18 nodes, 18 edges; complete connected graph. Continuous rectangular sweep verified against raw authored floor and all obstacles for every edge; all entire segments contained in conservative union. Minimum extra center-region boundary clearance 5.02 native px. No claim actual directional gait envelope, collision avoidance, complete navigation, runtime depth-crossing validation or measured 3D floor occupancy. Raw geometry inferred visually from source illustration. Floor footprints are not full projected occlusion masks. Geometry JSON contains SCENE-PACK 1.1 field shapes, not an active scene.json. Source-only intake; no navigation activation, no arbitrary stride, no destinations mapped to task states. Review overlay diagnostic only, not runtime screenshot.

Director [650,505] and Kapi [1110,535] retained; Lead proposed home [1410,520] instead of [1410,500] for clearance. If adopted, move Lead fixed contact shadow +20 px y and update depth to 519; do not silently alter immutable B07-r1. Artist supports proposed optional actor-owned contact reference in Lead receipt: independent anchor/offset/scale, same actor scale, foot position and depth minus 1; no hit-test/hotspot or collision geometry contribution; no fixed + moving duplicates. Lead to independently check geometry against current renderer validator, inspect specific path occlusion crossings, narrow aisle constraints, proposed home/grounding placement and actual gait before enabling. Existing 1x static review may remain unchanged until review.

### B05-r8 blink

exports/director-blink-r8.png 512x160 RGBA SHA256 7aa36e6e60a6f636063cd4509acb835bde8dcbd20af3d2e0a764e71d17fda9bb. Four distinct cells, anchor [64,156], timings 2200/60/80/60 ms. Exact B04 rest, exact alpha and all pixels below y45 identical across frames. Changed 0/196/201/192 pixels; bbox confined [57,28,81,42). New independently generated eyelid drawings registered inside bounded facial masks on original B03; source GIF and source pose PNGs preserved, full-body redraw not used. No body warp, no r1/r2 reuse. Eye region has minor registration softness at enlargement, especially far eye; native-scale readable. Isolated complete blink only, not final acceptance, full body animation, gait, delivery or working action. No cumulative scene or automatic activation.

Next: Lead independently verify both archives, review geometry/occlusion and isolated r8. Art continues faithful directional gait/delivery; no incomplete or distorted movement submitted as finished. Navigation disabled pending genuine gait and independent clearance. No fabricated events, no premature Director playtest, no coordination-engine modifications by Art, no STICKMAN edits, no paid services. No self-merge. Activation: only manual continuation if specialist conversation requires it. Director decision: none for technical review.
