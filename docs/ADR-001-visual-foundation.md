# ADR-001 — Adopt Star Office UI as visual foundation

Status: accepted product direction; integration candidate pending Director visual acceptance (2026-12-04).

The Director rejected Rainlight Lodge's artwork and layout. M0's coordination functions may be reused, but its renderer is not an approved visual direction. Start from the actual Star Office UI scene, Phaser renderer, sprites, furniture, animations and status zones. Keep the office full-width by default and layer a collapsible assignment desk alongside it. Preserve original art and author credit; do not publish restricted artwork in this public repository.

Upstream reviewed revision: `f29c107e9728a72f2635f10b4e8203b29b37221d` of https://github.com/ringhyacinth/Star-Office-UI. Code MIT; artwork terms specify noncommercial learning, demonstration and idea sharing. Continuing operational use beyond that wording requires clarification. Guest art attribution: LimeZu, Animated Mini Characters 2 (Platformer) [FREE]. Retain upstream LICENSE and notices.

The M0.2 downloadable integration candidate installs upstream locally, retains its original renderer, and adapts the existing Monolith task desk to project sanitized local task states onto upstream `/agents` and `/status`. No ChatGPT telemetry or session automation. Sandbox networking prevented upstream download and a full integration run; Python projection and static JavaScript syntax checks passed. Candidate source has been supplied separately and is not yet committed. M0's main-branch prototype is historical and rejected visually. The game repository remains untouched.

Acceptance: actual upstream artwork and animations are visible; no procedural replacement rooms; task desk does not obscure the scene by default; local task labels are explicitly distinguished from agent execution; Director signs off on the visual foundation before custom artwork work proceeds.
