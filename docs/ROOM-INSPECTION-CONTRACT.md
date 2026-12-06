# ROOMS-01 — project-specific room inspection, approved scalable architecture

Director approved the spatial architecture after STUDIO-SPACES-01 (#7439971969). Original Monolith B02-r2 HQ and SEATED-01 are retained. Medium: 8 agent offices; large: 10–12 agent offices, separate human Director. Stickman starts with a ten-agent two-floor program: seven configured specialist roles in packaged baseline, three vacancies, separate Director office. No new roster membership, actual live work/break telemetry, animation or production navigation. No new generation or credits authorized. No generic office grid: when no authored room is supplied, use honest text-only pending state, floor/room selectors, and existing recorded work inspector. Actual rooms are not assumed to exist from the program. This is not a production-ready large-studio environment.

## Authored room catalog (explicit offline diagnostic)

Existing verified releases/registry selection/atelier cannot auto-select catalogs. Start the local runtime with `--offline --room-catalog <catalog/rooms.json> --initial-project flyingdurian/stickman-vancouver`. Multiple distinct project catalogs supported; each must match its own configured project and not conflict with a primary scene. Original Monolith cannot be replaced by a room catalog. Separate scene-pack for original Monolith may coexist with Stickman catalog. Catalogs loaded explicitly, validated before startup; exact roster/slot ledger revalidated against engine at startup and view selection. No production activation. Catalog roots are private; do not put private art into source repository or CI. No artist script execution.

Example schema (illustrative hash placeholders only):

```json
{
  "version": "1.0",
  "project": "flyingdurian/stickman-vancouver",
  "capacity": 10,
  "slot_roles": ["lead", "art", "audio", "sim", "qa", "world", "gameplay", null, null, null],
  "rooms": {
    "floor-1-hub": {
      "directory": "floor-1-hub",
      "scene_sha256": "<sha256 of exact scene.json bytes>",
      "portals": [{"to":"office-1", "rect":[100,100,90,150]}]
    },
    "office-1": {
      "directory": "office-1",
      "scene_sha256": "<sha256 of exact scene.json bytes>",
      "portals": [{"to":"floor-1-hub", "rect":[20,100,90,150]}]
    }
  }
}
```

Actual native rects are artist-authored; example numbers NOT furniture or door geometry. Exact ordered slot role ledger derives from current roster planning snapshot and cannot silently reassign a delivered office if roster changes/reorders. Vacant slots null; no actor or desk role fabricated. Floor IDs and room IDs from `studio_spaces.space_program`; existing records may change roster later, which requires explicit ledger reconciliation. Role assignment remains one configured specialist role per planned agent, no automatic membership. Every supplied room is an independent ScenePack 1.1 `static-internal` with unique scene ID, exact matching project, complete native base rectangle, independent textures and rights/provenance. No walkable polygons, generic hotspots, navigation edges/nodes, moving actors, or duplicate actor/role appearances across supplied scenes. For room-specific workstation, use `review_workstations` with exactly its configured resident role and native rect; no other role or actor. Shared hub has no role-only workstation. Empty reserved office can be furnished without actor/role. One-off review_pose variants are not currently accepted in catalog rooms; author a stationary character as normal idle single frame if actual artwork exists. No borrowed Monolith avatars or fictitious Stickman characters. Actual pixel coverage and native assembled master comparison via developer environment_pixel_audit, plus manual visual review mandatory for delivered art before Director visual acceptance. Runtime only validates structure and exact bytes, not physical geometry, complete alpha or aesthetics. Exact rejected ART-H image may not be repurposed.

Doorway inspection links are not navigation paths. For a clickable authored entrance, both source and destination scenes must be present and connected by spatial program; provide reciprocal native portal rects, non-overlapping with other portal or desk rects. Renderer overlay is subtle, keyboard-accessible and scaled with current canvas; no authored entrance asserted to pending room. Inspection switches displayed scene only. All room assets validated and retained server-side within encoded budget; browser loads only selected scene textures. Request-local scope (project, room), unique scene IDs per project, no global selection. `/api/view?project=...&room=...` returns actual active scene or null plus directory metadata; `/scene-assets/<scene>/<asset>?project=...` remains project-local. Directory room selection resets old artwork controls during load; generation-fenced delayed/failed/superseded responses restore correct view. Project switch resets room to entry, URL preserves room for reload. Room records and work state stay in same project, no POST for view selection, room focus does not affect eligibility. Team overview groups actual roles by planned floor and exposes direct room jump, no vacancy role cards, no misleading active-scene-only illustration counts. Native detail resets on new scene.

## Next art gate: ROOM-A (bounded production proof, not concept art)

One actual representative Stickman Vancouver Lead Developer private office (`office-1`) and one actual adjoining first-floor arrival/common area (`floor-1-hub`). They should feel like a professional collaborative game-development workplace, preserve the visual strengths of original Direction C (rich painterly lighting, architectural depth, believable office furniture, city ambience) without cloning Monolith or residential bedroom. Consistent camera/projection, native scale and architecture across both scenes; each complete and independently composed, with a real visible office door and reciprocal transition area. No full 10-room building, tiled grid, call center, stitched annex, generic empty rectangle, concept-only mockups or expensive repeated generation. One actual desk and chair in lead office, role-only clickable native rect, original private character art not repurposed as Stickman identity. No new character required; author empty room first. Artist can use actual available permitted zero-extra-credit tools or report precise blocker. If both native layered scenes cannot be faithfully authored, report honest partial result and exact blocker, do not multiply. Native final assembled character-free master for each room is artistic acceptance reference; separate essential foreground/occlusion/lighting layers + clean environment and editable source, actual rebuild proof with hashes and documented local hidden-surface restoration. Deliver exact `scene.json`/PNG assets, room catalog fragment with paired authored doorway rects, source/provenance/hashes, native assembled PNGs. Lead independently verifies actual native composition, hashes, visual quality and runtime; Director approves actual assembled work before duplication into other offices. No production movement, roster appointment, task change, paid tool, generation credits, source overwrite, game edits, merge or automatic room approval. Existing seated Monolith work remains separate; don't duplicate SEATED-02 if already active. No new Animator or QA assignment until suitable art/testing milestone.
