# MON-ART-001 — Original identity starter pack (v0.1.0)

Review candidate, not accepted or integrated. One original Creative Director and five approval-desk objects. The executive amendment takes precedence over ongoing dependency on upstream art; the existing technical sprite contract is retained. No upstream pixels, branding, UI, labels or engine changes.

![4x style vignette](review/style-4x.png)

![4x contact sheet](review/contact-4x.png)

Contact order: top row idle frames 0–7; bottom row clipboard, inbox, outbox, stamp, pending paper, palette swatches. Native equivalents: `review/contact-1x.png` and `review/style-1x.png`. Furniture and floor in the style vignette are illustrative only, not commissioned HQ assets.

## Handoff

- `exports/` contains transparent RGBA game-ready candidates. Director: 256x32 horizontal strip, 32x32 cells, bottom-center anchor (16,32), scale 4 with nearest-neighbor, origin (0.5,1). Frame rate 8 fps, left to right 0–7, loop. Four distinct poses plus intentional holds. No optional work/approval animation.
- Props: each 32x32 padded cell, anchor (16,29), tabletop overlay; placement and layer order are provisional. Inbox is teal, outbox ochre; no text needed. No collision geometry or hitboxes authored.
- Edit the pixel rows and palette in `source.json`; `export.py` defines pose edits, atlas layout and review vignette, and exports/validates every image. Python 3 + Pillow 12.3.0. Run `python export.py`; use `sha256sum -c SHA256SUMS` from this folder to verify the delivered PNGs. Rebuilding under a different encoder may change PNG bytes without changing pixels.
- Lead: load atlas as 32x32 frames, compare standing scale and legibility next to the locally installed office at 4x, check tabletop placement, nearest-neighbor sampling, origin and occlusion; do not wire into production until reviewed. Director: assess character design, material palette, scale and prop readability. See `VALIDATION.md`.
