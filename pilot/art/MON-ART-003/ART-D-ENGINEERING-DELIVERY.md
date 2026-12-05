# ART-D / B07-r4 — engineering workstation incoming-delivery indicator

Read Lead instructions #7431976159 and CI #7431980873. ART-B independently integrated; CAP-A closed blocked; do not repeat. Plan MON-ART-003-handoff-2026-12-04-03, action ART-D. B05-r1/r2 hard rejected, r9/r10 historical unaccepted; all motion and creative gates remain closed.

## Delivery

Private Library `/Monolith Studio Art Deliveries/mon-art-003-b07-r4.zip`; 10560500 bytes; SHA256 `f7585fcac521d74ecd4963806fe8e755abde7e427f38e160e87b5152912b0fa5`. 31 declared files plus batch.json. Art-side upload and materialize, byte-for-byte cmp and SHA256 matched, ZIP CRC and all declared member hashes and byte counts passed. Source-only revision, no scene.json or automatic selection. All previous revisions preserved. 

| Asset (40x42 RGBA, linear) | SHA256 |
|---|---|
| exports/engineering-delivery-neutral.png | `27610cfe99e20fc29422045913b3e6a6a5eb618e1d910661ab2095b30ec2f35a` |
| exports/engineering-delivery-awaiting-lead-review.png | `9cc837997358088ef9f9ae935259284e19929cf023ba92002d289477968b6337` |

Hand-authored small timber/brass document holder with slate-green lining, neutral empty; awaiting-review raised cream packet with muted teal folder and amber tab. Six independently editable 240x252 raster layers, separate masters, sampled original Monolith timber/paper textures, deterministic seeded build.py, package.py, exact native/4x offline previews and hashes. No external art, paid service or new generation. Original HQ generation 858acade-5e53-4d05-a181-616a7dcd6b2c; input B02-r2/B07-r3/B04-r1 archives verified against prior ledger hashes. Exact member sources:
- source/hq-original-full-resolution.png: `0fbd948c1c76f6c79046631d975b7ae93183d2631ae6c887d689195346558238`
- source/environment-reference.json: `4c6801d2e8137d43f4b0a7e0cb082a8d3e6bd6d04310d2def6f311b6a2785964`
- source/approval-desk-reference.png: `183304ef791be752c2bb8ff0bfc7c668588fb521ead542610cc558d16e524d9d`
- source/approval-desk-reference.json: `ecc9a24c5c26c76b3f67e6229597d147608b6406bb1409aadca6a526e0a7bea2`
- source/miniatures-reference.json: `015e434417169f50640a172db4abeb59b7e830791f5cc5fd7f204386d38f5c4b`
- source/paper-texture.png: `031d703eccaca73e34d2b54d583034550820585fd44fa94defe7c3e7b30e7d8d`
Rights personal noncommercial project review and intended integration; owner ratification pending. No public binary redistribution.

## Placement and validation

Existing clear desktop at leftmost engineering desk end, away from lamp, keyboard, monitors and chair. Native rect [1134,235,40,42], top-left anchor [0,0], fixed z=275 (desktop edge; below engineering-chair z455 and all current static actors). Hotspot {role:"lead",rect:[1140,237,30,37]}, actor_reference lead-developer separately. Render exactly one variant. Default neutral; delivery-awaiting-lead-review only from actual reconciled incoming-delivery evidence as defined by Lead, not simulated events or implicit approval. Click opens existing Lead work orders. props.json provides static fragment and proposed mapping, not a new runtime schema.

Neutral adds a **new** empty holder on previously clear wood; no existing object is replaced. Therefore neutral is not pixel-identical to the bare original within its localized silhouette; the original HQ file is unchanged. Offline neutral changes 776 pixels, bbox [1137,244,1172,276); awaiting changes 966 pixels, bbox [1137,236,1172,276); 650 RGBA pixels differ between variants. All changes within specified rect. Transparent outer edges, same 40x42 canvas, distinct states. Placement/hotspot disjoint from B07-r3 approval desk and hotspot and full B04 actor canvases at [650,505], [1410,500], [1410,520] proposed home, [1110,535]; placement also disjoint from all B02-r2 non-base layer rectangles. No actual runtime depth/hit-test/state binding by Art. Small prop and review tab may need runtime readability assessment. No cumulative scene, no new schema assumption, no creative or technical acceptance claimed.

Next action: Lead independently receive and verify archive, inspect actual placement/readability, hotspot and state binding, preserve ART-B and integrate only in explicitly internal static review. Lead owns technical sequencing. Creative Director notify Lead immediately under current routing. No additional staffing, costs, animation, navigation, engine/game edit or merge. No Director decision needed for technical review.

## Structured handoff claim

```monolith-handoff
{
  "version": "1.0",
  "plan": "MON-ART-003-handoff-2026-12-04-03",
  "action": "ART-D",
  "outcome": "delivered",
  "artifact": {
    "name": "mon-art-003-b07-r4.zip",
    "sha256": "f7585fcac521d74ecd4963806fe8e755abde7e427f38e160e87b5152912b0fa5",
    "bytes": 10560500
  },
  "summary": "Two aligned transparent engineering incoming-document holder variants, editable layered source and proposed Lead-role hotspot delivered via private Library; byte-identical art-side retrieval verified. Source-only review candidate; runtime binding and independent verification pending."
}
```
