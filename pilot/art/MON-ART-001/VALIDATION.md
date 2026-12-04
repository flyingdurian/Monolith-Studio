# MON-ART-001 validation evidence

Local execution (Python 3, Pillow 12.3.0): `python export.py` completed successfully with output:

```
PASS: RGBA, binary alpha, dimensions, nonempty cells, bounds, locked soles, exact nearest-neighbor review sheets.
```

- All six runtime PNGs decode as RGBA; alpha values are only 0 and 255; all eight Director cells and five prop cells are nonempty and within bounds. Atlas is 256x32; each prop is 32x32. The character's bottom three pixel rows are invariant throughout the cycle.
- Contact sheet 256x72 -> 1024x288; style vignette 128x80 -> 512x320. Enlargements are exactly nearest-neighbor; review images are indexed PNGs, not runtime assets. The enlarged contact sheet and initial style vignette were inspected visually; facial pixels were revised for readability. Four unique idle poses with duplicate holds are intentional.
- SHA256SUMS covers all ten delivered PNGs; Git blob IDs can independently verify byte equality between local and uploaded files.
- **NOT RUN:** actual Phaser scene/locally installed upstream office, runtime animation playback, desk occlusion and scale comparison. Sandbox DNS prevented access to GitHub from the execution environment; repository operations were done through the GitHub connector. No engine integration, performance claims, or Director acceptance. Vignette is a neutral original scale/lighting illustration, not proof of renderer compatibility. No optional approval/work strip; this candidate intentionally limits scope to idle.
