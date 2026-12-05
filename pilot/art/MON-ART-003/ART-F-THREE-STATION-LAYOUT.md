# ART-F / B07-r6 — three-workstation HQ static layout proof

Read canonical issue #4 Lead checkpoint 7433234025, LAYOUT_PLAN and docs/STUDIO-MODULES-AND-REVIEW.md at engineering draft PR #7 4bcc8b6ab5d7042f1653e17d785a1cb568540ba3, and latest QA-A closure / Lead checkpoint 7433497501. Exact configured role IDs director, lead, pixel-art verified in pilot/original_checkpoint.py. No duplicate specialist dispatch. B05-r1/r2 rejected; all motion/creative/navigation gates unchanged.

## Delivery (partial, review-only)

Private /Monolith Studio Art Deliveries/mon-art-003-b07-r6.zip, 28428805 bytes, SHA256 `6972977fb9607d2e9aa7c4b0cf4ee1434fc1d70b5308adfddd30194ec5855bbf`; 64 declared members plus batch.json. Art-side upload/materialize/cmp, ZIP CRC and every member size/hash passed after retrieval. Existing five input archive/member ledgers checked, copied exact members listed in source/source-ledger.json. Source-only interactions batch, no active scene.json or automatic selection. Personal noncommercial review and intended integration, owner rights ratification pending. No public art binaries.

Native 1672x1281 composition retains original HQ exact first 941 rows, two existing desks and meeting/lounge. One new 620x340 front atelier annex at [860,941], original B03-derived provisional human sprites 210/210px and Kapi 100px shown in offline composition only with unchanged original actor-owned shadow sources. No pixel-art character fabricated; role explicitly unillustrated. ART-B/D props and ART-E rain remain separate original assets; offline proof includes neutral props and rain first frame only. Prior art unchanged. New workbench assembled from hand-authored projected surfaces with original timber/floor samples, original masked pen display and lamp, new paper/mat/brush cup, new floor and architectural trim; no new generative image, paid service or external asset. New annex is simpler, less painterly and less integrated than original room. Full newly painted Direction C room and seamless illustrated modular kit not achieved. This is the valid static composition and geometry fallback explicitly permitted by LAYOUT_PLAN, not a claim of completed physical studio art.

## Geometry and editable source

Main entrance: north threshold local x240..530 (world x1100..1390, y941). Proposed alternative to original south-only planner; original floor extended through authored opening. Reusable workroom module south_entry [350,170], capped in main proof. Separate two-instance demonstration 1240x436 with shared 96px south corridor, independent repeated furniture and continuous floor material, explicit trim; five static sweeps pass. No extra roster seats or pilot layout produced. module-inventory-diagnostic.json has one actual workroom candidate and a clearly labeled geometry-only hypothetical shared module, not independently illustrated shared-room asset. Main shared facilities remain original artwork. No Lead allocator or browser test by Art.

New desk physical footprint [910,1079,297,95], standing [1039,1193,122,34], center [1100,1210]; proposed role-only hotspot {role:"pixel-art",rect:[913,961,295,213]}; no new actor id. Desk and equipment layer z1174/1175, 620x340 at [860,941]. Existing director/lead homes [650,505]/[1410,520], Kapi [1110,535]. Exact original B02 masks and coordinates preserved. Character-free expanded base plus original masks and new workbench/equipment recomposes pixel-identical to full static proof. Independent source build with archived inputs reproduced all 9 export PNGs and 3 core geometry/layout files byte-for-byte.

Continuous rectangular static envelope [61,17] half-extents (old [43,12] scaled 1.4 and rounded conservatively), 23 proposed connected edges clear inferred floor and obstacles, min obstacle margin 1.327018px, min floor-boundary margin 21.377558px. Old engineering-front→lead-home direct segment intersects at revised envelope; proposed detour [1300,520]. Four new annex segments from lounge-south. Tight margins and inferred geometry not robust/gait clearance or actual navigation. No movement, active nav or runtime state invented. Lead should independently inspect visual coherence, exact role mapping, geometry/join, mask depth and whether the partial proof is useful; do not activate as production. No engine/game changes, expense, commission, merge or creative acceptance.

## Exact hashes

- exports/atelier-equipment.png: `008c05212e269d6f68cb9d975baed18a39f03fe2e02e6081c898c3b4533c50b5`
- exports/atelier-floor.png: `387dda265647fc959739e2da7457dd1a98f1337e01bda9c835b7f06ee6fb782c`
- exports/atelier-module-preview.png: `7940ba08a1771834c080f07e137a24f1804d84d57e024c77b246951fba1988db`
- exports/atelier-south-cap.png: `1dc3b2be9b379b18b7606f99ca2b1bf70d18e908e27392c0a5cd10a9c6662ff6`
- exports/atelier-trim.png: `d4fc2c646572f2b14b88e42fc960342d448d83f54912799a9c67e2f8e6b74da3`
- exports/atelier-workbench-shadow.png: `e314dbebc2801350a0e24a0ae1fb39b2bafd7a2bc3ee5e948d075356be6c026e`
- exports/atelier-workbench.png: `2d7be6cddcddb1b130cd9221807b65a98c1deb57f74a6a26772fa19057133180`
- exports/hq-extended-base.png: `807035c05fa31a34b47410df1f8d2d12f7412c2930c78edbc79e17c1a23cd4cd`
- exports/hq-three-station-proof.png: `6bd9bd73a2f915dd9d91902d104aa5154181f256b08ef3904d19689f25ea44ce`
- layout.json: `5a8a5a877668b80bd7a5633ca1bae303e1582a11bf3ce5fa6b2535fe81c01afe`
- geometry-study.json: `1fbf1f8616edc9fc16e11f3542254e9987c760edad5b336f2d00a8f69f4f4e4a`
- module-inventory-diagnostic.json: `505c094be9795b3d5a7a625bf501df922432b0a4d2ad7a0a6df28355f7ddfc7d`
- module-join-validation.json: `3d03ff598f366e9c5097664c43e023948a39687695a974f09ff88888463c62d1`
- source/source-ledger.json: `7cf696a642167b282de1aae5eb25a44b1c2811fb404e4229b1e24cb534402515`

Director notify Lead immediately. Lead owns next sequence. No additional Director decision needed for independent technical review.

```monolith-handoff
{
  "version": "1.0",
  "plan": "MON-ART-003-handoff-2026-12-04-05",
  "action": "ART-F",
  "outcome": "delivered",
  "artifact": {
    "name": "mon-art-003-b07-r6.zip",
    "sha256": "6972977fb9607d2e9aa7c4b0cf4ee1434fc1d70b5308adfddd30194ec5855bbf",
    "bytes": 28428805
  },
  "summary": "Partial ART-F: source-derived 1672x1281 three-workstation static composition/geometry study, exact original HQ with 620x340 Pixel Art atelier annex and independent reusable desk/floor/equipment/trim layers; original two human identities and Kapi scale retained, pixel-art role has no invented actor. Two-instance south-corridor join study and 23 connected static swept-footprint segments verified offline. Full painterly Direction C annex and seamless illustrated modular kit not achieved; proposed alternative north threshold and narrow clearance require Lead review. No runtime/navigation/creative acceptance. Private Library byte-identical retrieval verified."
}
```
