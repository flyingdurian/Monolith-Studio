# MON-ART-003 — B06-r3 / B05-r7 / B07-r1 incremental review

Canonical issue #4, draft PR #6. Direction C approved as direction only; B05-r1/r2 hard rejection binding, r3–r6 unaccepted. No rejected animation reused. Original B03 masters and B04 sprites preserved. Latest Lead receipt #4 comment 7427139544, CI follow-up 7427144364 reviewed: B02-r2/B06-r2/B05-r6 intake and static review passed, r6 not activated. CI success does not grant creative acceptance. Existing engineering PR #7 remains separate. No new format requirement. Prior AGENTS.md draft remains subject to authorized adoption.

All three private archives uploaded to /Monolith Studio Art Deliveries/, listed, retrieved, byte-compared and SHA-256 verified. ZIP member hashes and metadata locally verified. Independent Lead intake and runtime review of these three new archives pending. No public art binaries, owner rights ratification pending (personal noncommercial review/integration only).

## mon-art-003-b06-r3

Archive: mon-art-003-b06-r3.zip; 9671569 bytes; SHA256 `ad56439ac0d9a27b1e2048ef67ee9117f3a95ee508aa6a0c8a7a5a4a2f34805a`; 36 declared files plus batch.json. Nine 512x560 RGBA portraits; five prior exports byte-identical; four new Director/Kapi variants.

## mon-art-003-b05-r7

Archive: mon-art-003-b05-r7.zip; 1662089 bytes; SHA256 `5472cba94725d26cba95c81b9b2e5f897b3b7ea8fe91e52330485ef9ebe428d9`; 18 declared files plus batch.json. Isolated Kapi eye opening/closing attention loop; exact B04 resting frame; three distinct eye poses, four cells, 3440ms.

## mon-art-003-b07-r1

Archive: mon-art-003-b07-r1.zip; 7166424 bytes; SHA256 `816115bdfe1bb9eb5768165b4ad1c7cb057bf07981ae801a2012a881fdb3b71a`; 17 declared files plus batch.json. Partial B07 grounding: three 128x40 RGBA contact shadows, placement metadata, before/after offline composites. No collision/navigation/hotspots.

### B06-r3 identity / expression notes
All five B06-r2 portrait PNGs byte-identical. Four new 512x560 RGBA variants, alpha exact to each neutral. Director concerned: 1,576 changed pixels [264,200,317,306); pleased: 809 [277,282,317,306). Newly AI-rendered eyebrow/mouth features registered locally using exact original portrait base; source GIF/frames retained. Kapi concerned: 2,122 pixels [184,176,249,231); pleased: 1,657 [183,176,249,232). Kapi generator twice produced wrong character, excluded; eye and eyelid artwork individually authored using curves, shading, original fur repair and restrained cheek tint. Kapi open eye reads attentive more than distressed; pleased is close to existing contented neutral. Eye rendering is simpler than original at enlargement; Director pleased subtle. Review actual ~274x300 human / 220x241 Kapi panel-scale sheet; no exaggeration or replacement of exact outfit/body/identity. All nine portraits available as separate files, expression map in portraits.json. No scene.json.

### B05-r7
exports/kapi-attention-r7.png 512x160 RGBA SHA256 3f0a927ec63f611e5ff257659171c20208ef59b92b0bdb04b96ef8640bedf4ec. 128x160 cells, anchor [64,156], loop durations 2500/110/720/110ms. Three distinct independently drawn eye poses (half-open reused during closing), alpha exact, unchanged original body outside small face region, original B04 resting sprite byte-identical at decoded pixel level. Eye artwork comes from newly drawn B06-r3 Kapi layers, not B05-r1/r2. No body warp, gait, work, delivery or cumulative scene. Isolated complete facial attention action only; not final production or high-fidelity full-body animation. No walking candidate passed this turn; mismatched generated walking sheets excluded. No automatic activation; Lead may review separately.

### B07-r1 grounding
Three independently authored ambient/contact alpha masks using actual foot/paw footprint positions at original 100% scale; soft warm contact opacity. Proposed native positions and rects in grounding.json:
- Director [650,505], rect [586,485,128,40], z=504, SHA256 7c77281c05b43b8e393d8dac2ce62ab2318bc07847c39a12b217d9f0d3fa99d6
- Lead [1410,500], rect [1346,480,128,40], z=499, SHA256 c87c36f20da07c8fcf23170d0d7d9e66847891ca17085b080b7423d95ba5ed16
- Kapi [1110,535], rect [1046,515,128,40], z=534, SHA256 bb21bb7baebe6b406f6f691ebba153a992422eca778aeee95511141ba5bd5386
All textures 128x40, anchor [64,20], linear sampling, transparent border, original floor and sprites unmodified. Fixed placement only; not moving shadows. Source profiles/rebuild instructions and native before/after comparison included. Lead can add static shadow layers for internal review; when movement is eligible, shadows must follow feet and depth, not remain in place. Request Lead review actor-relative shadow support later only if needed; no engine changes by Art. B07 still requires authored walkable floor/obstacle polygons, connected nodes and swept foot clearance; previous Lead 159-sample observations show substantial mask overlap, not collision proof. Keep navigation disabled, no arbitrary stride. No scene.json in this partial revision.

### Next action
Lead: verify and catalogue new archives, use B06-r3 and optional B07-r1 layers in explicitly static internal review, inspect r7 isolated motion separately; report actual portrait clarity, grounding/depth and geometry constraints. Do not activate any B05 revision as production. Art: continue genuine anatomically consistent directional walk/delivery, Director idle and B07 floor/obstacle graph with the latest route findings; preserve identity and rejection. No fabricated events, no Director playtest until eligible. Activation: manual continuation only if specialist conversation is not active; Director decision: none for technical review. Both PRs remain unmerged; no coordination-engine or STICKMAN edits by Art, no paid external services.
