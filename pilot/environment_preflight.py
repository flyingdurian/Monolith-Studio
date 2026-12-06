"""Opt-in layout preflight for a continuous, fully composed HQ concept.

Run after ScenePack validation. Geometry only: opacity metadata is not pixel
alpha, and a full-frame rectangle does not establish artistic quality.
Existing isolated previews and archived diagnostics are not subject to this gate.
"""
import argparse
import json
from pathlib import Path


def preflight(manifest):
    w, h = manifest['size']
    layers = manifest['layers']
    assets = {a['id']: a for a in manifest['assets']}
    # Only the lowest depth is the background plane, not furniture, actors,
    # shadows or trim that happen to cover part of an unfinished background.
    depth = min(layer['z'] for layer in layers)
    base = [l for l in layers if l['z'] == depth and
            l.get('opacity', 1) == 1 and 'frames' not in l]
    rects = [l['rect'] for l in base]
    xs = sorted({0, w, *(x for x, y, rw, rh in rects),
                 *(x + rw for x, y, rw, rh in rects)})
    covered = 0
    for left, right in zip(xs, xs[1:]):
        intervals = sorted((y, y + rh) for x, y, rw, rh in rects
                           if x <= left and x + rw >= right)
        end = 0
        for lo, hi in intervals:
            if hi > end:
                covered += (right - left) * (hi - max(lo, end))
                end = hi
    native_base = [l['asset'] for l in base if l['rect'] == [0, 0, w, h]
                   and assets[l['asset']]['size'] == [w, h]]
    missing = w * h - covered
    return {'size': [w, h], 'canvas_pixels': w * h,
            'base_rectangles': rects, 'uncovered_pixels': missing,
            'uncovered_fraction': missing / (w * h),
            'native_full_frame_base_assets': native_base,
            'layout_preflight_pass': missing == 0 and len(native_base) == 1,
            'creative_acceptance': False,
            'scope': 'rectangular coverage only; verify pixels, perspective, composition and art separately'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', type=Path, help='already validated scene.json')
    args = parser.parse_args()
    report = preflight(json.loads(args.scene.read_text(encoding='utf-8')))
    print(json.dumps(report, indent=2))
    return 0 if report['layout_preflight_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
