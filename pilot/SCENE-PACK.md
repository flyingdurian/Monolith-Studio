# Original scene pack 1.0 (additive production contract)

Status: internal renderer compatibility specification, not a creative approval. ADR-002 supersedes earlier fixed-size art guidance. MON-ART-002 may use 1600×900, 1920×1080 or another deliberately chosen native size (supported 320–4096 per dimension), variable frame rectangles, distinct sprite proportions, pixel or illustrated rendering, and larger portraits. The engine has no opinion about room geometry. The Pixel Art Director owns composition and art direction; Lead owns technical integration.

## Delivery

A pack is an original, self-contained folder containing `scene.json` plus PNG assets, editable sources, provenance, rights notices, SHA-256 manifest and visual review evidence. Do not copy/trace upstream art. No third-party assets without explicit applicable rights. Do not include credentials, private conversation links or project data. English only. Use independent IDs and versioned files; no overwrite of previous deliveries. Keep art-only PRs separate from engine changes. All authored artwork remains pending Director creative acceptance until actual integrated review.

`scene.json` example (schema illustration; names and hashes are placeholders, not shipped art):

```json
{
  "version":"1.0", "id":"hq-slice-001", "project":"flyingdurian/Monolith-Studio",
  "size":[1600,900],
  "assets":[
    {"id":"hq-base","path":"exports/hq-base.png","size":[1600,900],"sha256":"<64 lowercase hex>","filter":"nearest","license":"project-review","provenance":"original artist delivery"},
    {"id":"director-idle","path":"exports/director-idle.png","size":[512,128],"sha256":"<64 lowercase hex>","filter":"nearest","license":"project-review","provenance":"original artist delivery"},
    {"id":"director-portrait","path":"exports/director-portrait.png","size":[512,768],"sha256":"<64 lowercase hex>","filter":"linear","license":"project-review","provenance":"original artist delivery"}
  ],
  "layers":[{"asset":"hq-base","rect":[0,0,1600,900],"z":0,"opacity":1}],
  "actors":[{"role":"director","position":[400,650],"anchor":[64,128],"scale":1,"z":100,
    "clips":{"idle":{"asset":"director-idle","frames":[{"rect":[0,0,128,128],"ms":180},{"rect":[128,0,128,128],"ms":180},{"rect":[256,0,128,128],"ms":180},{"rect":[384,0,128,128],"ms":180}]}},
    "portraits":{"neutral":"director-portrait"}}],
  "hotspots":[{"role":"director","rect":[320,480,240,200]}],
  "walkable":[[[80,420],[1480,420],[1480,850],[80,850]]]
}
```

- Coordinates are native scene pixels, +x right/+y down. Frame rectangles are source PNG pixels; anchor is within every frame, normally feet/bottom center. `position` is scene-space anchor. Uniform actor `scale` is art-directed; no implicit 4x rule.
- Layers and actors share ascending `z`: background, furniture behind, actors, foreground occlusion. Layer rect is destination geometry. Alpha blend optional lights with `opacity`. The current renderer supports static layers, sprite clips and portraits; walkable polygons are metadata for future pathfinding, not working navigation.
- `idle` is required. Optional `working`, `delivery`, `review`, `blocked`, `accepted` clips are mapped to recorded workflow state only. `walk` may be delivered for future navigation. Missing state clip falls back to idle. No fabricated live activity. Actual status is always readable in the task desk.
- `portraits` supports `neutral`, `concerned`, `pleased` and other variants; current desk selects among the first three. Transparent portraits recommended at 512px+.
- `hotspots` are bounded interactive rectangles associated with role IDs. Project roster remains authoritative; unknown roles do not render or respond. Other roles remain accessible via department list. Project pack is isolated by `project`.
- `nearest` preserves pixel artwork; `linear` permits illustrated portraits/environment layers. Limit decoded resolution and asset bytes; validator checks declared dimensions, hash, safe relative paths, unique IDs, clip rectangles/durations, transforms and roles. Runtime browser decoding is separately tested. No automatic claim of artistic quality from validation.

## Internal integration

`python launch.py --scene-pack path/to/pack --no-browser` serves only validated PNG bytes through local allowlisted IDs. The main interface selects the pack only for its matching project. Without a pack the historical rejected M1.2 renderer is retained solely for engineering tests. No Director installation/playtest requested. Scene artwork remains independent of SQLite, GitHub, candidate identity and MSRP.

## Review gate

A single actual scene with a readable Director/Lead interaction, coherent perspective, rich environmental detail, no repetitive cards, distinct silhouettes, meaningful pose changes, uncluttered English UI and readable task text. Capture actual runtime at native and typical desktop sizes, with and without report panel, plus short animation footage when feasible. No placeholder art shown as a creative deliverable; no full campus until this slice passes Director review.
