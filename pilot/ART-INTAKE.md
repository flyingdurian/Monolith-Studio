# MON-ART-003 — incremental production delivery protocol 1.0

Canonical work order: #4. Direction C selected; all batches are review-only, never creative acceptance. Keep MON-ART-002/PR #5 as exploration evidence. Capybara is a roleless companion (actor id e.g. capybara, omit role), not a specialist.

## Transfer and checkpoint sequence

Deliver each batch immediately when usable; do not wait for seven. Use private Library folder /Monolith Studio Art Deliveries/ (active delivery location per issue #4; older /Monolith Studio/MON-ART-003/ copies remain historical) or a verified art-only GitHub branch/PR if rights permit public redistribution. Archive names match batch IDs. Post issue #4 comment with file name, exact SHA-256, bytes, stage, revision, concrete limitations and Library path or commit; no inline thumbnails as substitutes. Upload the previous v0.2 archive separately as historical reference. Lead independently materializes and hashes each archive. If Library is unavailable to a specialist, report the specific upload error; do not claim transfer succeeded. No Director file relay unless transfer actually cannot be completed. No private project data, conversation links, secrets or third-party restricted art in an archive.

| Batch ID prefix | Stage | Minimum usable delivery |
|---|---|---|
| mon-art-003-b01 | environment | Original character-free full-res HQ PNG; editable master/source, provenance, no boards |
| mon-art-003-b02 | occlusion | Clean base + independently transparent occluders/lighting; layer positions/depth; cumulative scene.json |
| mon-art-003-b03 | character-masters | Three coherent original identity masters, transparent layers where available; no runtime claim |
| mon-art-003-b04 | miniatures | Transparent native-size sprites with anchors, role association only for human specialist actors |
| mon-art-003-b05 | animation | Genuine authored aligned frame strips/atlases; durations, loop, per-frame anchors, source; cumulative runtime scene |
| mon-art-003-b06 | portraits | Matching portraits and expression exports; identity and edge checks |
| mon-art-003-b07 | interactions | Approval/engineering props, hotspots, navigation, cumulative complete scene.json and evidence |

Use immutable revisions e.g. mon-art-003-b01-r1.zip, then r2, never overwrite. A batch may include a cumulative runtime scene (scene.json at root); when present include every referenced PNG in that ZIP. Character-master-only batches need not be runnable. Scene pack 1.1 remains the renderer contract; the intake envelope is additive.

## Batch 01 reconciliation

Specialist `MON-ART-003-batch01-v0.1.0.zip` = canonical `mon-art-003-b01-r1` covering B01 and the **initial** fixed-mask subset of B02. No duplicate assignment or second environment required. Preserve original file and immutable revision. B02-r1 remains available for refined occlusion; next character batch is B03-r1. The pinned compatibility bridge `python art_batch01.py PATH.zip --store local-data/art-intake` verifies original archive and ledger, includes exact original archive within the normalized envelope, runs standard intake, and retains the exact original scene/PNG bytes. Future batches use the canonical envelope. IDs: `creative-director` role `director`, `lead-developer` role `lead`, `kapi` with no role. Rights remain personal review/integration only; no public binary redistribution.

## batch.json (root)

Example shape; SHA and byte count must be calculated from actual bytes, not copied placeholders.

    {
      "version":"1.0", "project":"flyingdurian/Monolith-Studio",
      "assignment":"MON-ART-003","id":"mon-art-003-b01-r1",
      "stage":"environment","creative_status":"review-only",
      "files":[{"path":"exports/hq-clean.png","kind":"clean-base",
        "sha256":"actual 64 lowercase hex digits","bytes":123456,
        "license":"actual applicable rights statement",
        "provenance":"actual creation/source record"}]
    }

Declare every file except batch.json itself. Optional "scene":"scene.json" identifies the declared root runtime scene. Include editable/source files as ordinary declared files, never executable import hooks. Only technical verification happens on intake; no automatic activation, publishing, acceptance, or script execution.

    python art_intake.py PATH.zip --sha256 EXACT_HASH --store local-data/art-intake

The CLI verifies archive hash and member bounds, safe paths, individual hashes/sizes, required metadata and runtime manifest when supplied, preserves original bytes and writes a local receipt. A clean-base-only B01 is automatically wrapped in a minimal ScenePack 1.1 at its exact native resolution; no invented sprites, fake occlusion, or fabricated animation. It is eligible for internal environment composition review. Start explicitly via launch.py --scene-pack local-data/art-intake/mon-art-003-b01-r1. Work desk remains available; no actor-based interaction until artist supplies geometry/characters. Do not show this as a complete creative checkpoint.

## Animation production decision

Preferred hybrid workflow: first approve matching master identity / turnaround and native-size silhouette per character. Isolate clean body/head/hair/clothing/arms/legs/eyes/props in editable transparent layers; establish feet origin and pivots. For subtle idle, blink, breathing, typing and prop handoff, author restrained key poses or layered motion in a free local editor, then bake aligned straight-alpha PNG frames. For walk cycles, turning, distinctive delivery gestures and capybara locomotion, use explicitly authored key poses and in-betweens where required; do not treat crops from a concept board, arbitrary whole-body translations, or repeated identical poses as genuine animated assets. Hybrid layered source is acceptable; current runtime consumes baked frames so artist need not solve a live skeletal rig. Use independent per-frame anchors and 80–150 ms timing as starting points only, preserve full detail and clothing/hair continuity. No interpolation that melts identities, doubles limbs or contaminates alpha. Confirm foreground occlusion and actual scale against clean scene.

Start with a single high-quality idle + walk proof for each identity and one Lead delivery action. Review loop, silhouette, foot sliding, transparency and frame alignment at native size, before expanding sequences. Then work/review/approval, environmental lights/steam etc. Provide source, atlas, exact durations, actual contact sheets or short clips and honest limitations. No broad roster/campus or further A/B/C exploration.

## Lead review per batch

Record received archive hash, file identities, exact native resolution, metadata/rights review, usable vs incomplete components, runtime capture/test references where applicable, defects and concrete next action in #4 or its PR. Distinguish hash/format validation from independent artistic/animation review; receipt is not a creative decision. Review screenshots/footage internally before submission to Director. Do not use placeholders in the eventual creative review.


## Local registry and explicit internal review

`python art_registry.py --store local-data/art-intake receive PATH.zip --sha256 EXACT_LEDGER_HASH` performs existing intake then registers the exact batch. For an already-intaken immutable batch, use `register BATCH_ID --sha256 EXACT_LEDGER_HASH` instead. `list` lists technical records and current known revision dispositions; `view PROJECT` includes local review selection and activity. `select PROJECT BATCH_ID` explicitly selects an eligible scene for internal review; `clear PROJECT` removes selection without deleting art. `python launch.py --registered-review` opts in to loading saved selections, replays integrity checks, and fails closed if files changed or creative rejection now applies. Existing explicit --scene-pack remains supported. Registry does not choose latest or mark anything accepted; historical rejected archives can be catalogued, never selected. Source-only batches cannot be selected. `/api/art-registry` exposes active-project technical registry metadata read-only, no absolute filesystem paths. No Library polling or automatic remote downloads. Clip inventory counts frame rectangles and declared durations, not artistic fidelity or distinct pixel poses. No source scripts executed. B05-r1/r2 remain binding rejected.
