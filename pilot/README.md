# Monolith Studio — internal engineering / art production reset

M1.2 is creatively rejected. **Do not install or request Director playtesting of this engineering-only checkpoint.** See `../docs/ADR-002-visual-production-reset.md` and MON-ART-002 #4 for the revised original anime/chibi headquarters direction. The prior placeholder renderer is preserved for regression only.

## Internal engineering

Python 3.10+ standard library only. `python launch.py --no-browser` runs the local read-only GitHub/SQLite coordination application at 127.0.0.1:19001. `--data-dir` selects the isolated database. Back up prior `local-data` before upgrading. `--scene-pack path/to/pack` enables a validated project-specific original scene; see `SCENE-PACK.md`. No upstream runtime/assets required. No private chat activity telemetry, no automated submissions. GitHub token optional via local environment, never frontend or repo. No paid services.

## Reconciliation

Preserves M1.1 and M1.2 SQLite state, exact candidate IDs and reports. Rainline Yard 01 independent QA completed (HOLD); ENGINE-010 #52 and ART-006 #53, AUDIO-005 #54, GAMEPLAY-002 #55 are recorded as current work orders. The initial ready queue is curated from the retrieved evidence; confirm conversations have not already been activated. New issue titles mapped through explicitly project-scoped prefixes become proposals, not proof of readiness. Exact delivery PR observations and structured report claims generate Lead review notifications, suppress accidental activation, and never auto-promote validation/integration/release/creative acceptance. Explicit approval requests are separate. Record manual handoff and evidence; a new PR revision creates a new review notification. Unstructured prose needs reconciliation; exact candidate approval remains authorized/manual. MSRP 1.0/1.1 unchanged; adoption still pending authorization.

## Internal tests

`python -m unittest -v test_engine test_m11 test_m12 test_reset test_scene`. `smoke_reset.py` is external CI-only Chromium validation with actual packaged local HTTP and read-only GitHub sync. It tests a synthetic scene fixture only for technical compatibility, not visual quality. No game repo edits. Current artwork is intentionally not a creative deliverable. Await production art PR before actual visual review.
