"""Developer-only full-frame review evidence. Requires Pillow; not a runtime dependency.

A complete native base rectangle can still contain transparent gaps. Inspect the
actual clean environment pixels (not actors, ambient/attention props or shadows
used to fill gaps). This is a structural completeness test, not an aesthetic
score, physical layout, navigation clearance, or creative acceptance.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image
from environment_preflight import preflight
from scene_pack import ScenePack
from art_decisions import check_runtime_pack


def load_rgba(raw, expected=None):
    """Decode an exact PNG; reject animation and oversized concept textures."""
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!='PNG' or getattr(im,'n_frames',1)!=1 or (expected is not None and list(im.size)!=list(expected)):
            raise ValueError('Single-frame native PNG with matching dimensions required')
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load();return im.convert('RGBA')


def pixel_coverage(image):
    """Exact alpha coverage, no black/color-based aesthetic threshold."""
    alpha=image.getchannel('A');counts=alpha.histogram();total=image.width*image.height
    incomplete=total-counts[255]
    return dict(size=list(image.size),canvas_pixels=total,opaque_pixels=counts[255],fully_transparent_pixels=counts[0],partially_transparent_pixels=incomplete-counts[0],nonopaque_bbox=list(alpha.point(lambda x:255 if x<255 else 0).getbbox() or []),complete_native_coverage=incomplete==0)


def review_concept(path):
    path=Path(path)
    if path.stat().st_size>64*1024*1024:raise ValueError('Concept PNG exceeds 64 MiB review budget')
    raw=path.read_bytes()
    with Image.open(io.BytesIO(raw)) as im:
        if any(n<320 or n>4096 for n in im.size):raise ValueError('Concept native dimensions must be 320..4096')
    im=load_rgba(raw);coverage=pixel_coverage(im)
    return dict(kind='flattened-clean-concept',sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),pixel_coverage=coverage,structural_pass=coverage['complete_native_coverage'],creative_acceptance=False,visual_review_required=True,production_navigation=False,notice='A full opaque image may still have poor design, blank opaque regions, baked characters or inconsistent perspective. Inspect the full image manually.'),im


def review_scene(root):
    """Assemble declared stationary clean layers in stable z order at native size.

    Dynamic props, ambient layers and actors are deliberately excluded. Their
    presence cannot conceal gaps in the assembled clean environment. Alpha
    counts on resized layers are diagnostic; native authored layers preferred.
    Pillow resampling is not a claim of pixel equality with browser Canvas.
    """
    pack=ScenePack(root);check_runtime_pack(pack);m=pack.public
    if m.get('review_mode')!='static-internal' or any('frames' in l for l in m['layers']):raise ValueError('Stationary clean scene layers required')
    textures={a['id']:a for a in m['assets']};im=Image.new('RGBA',tuple(m['size']));scaled=[]
    for l in sorted(m['layers'],key=lambda l:l['z']):
        a=textures[l['asset']];x,y,w,h=l['rect'];layer=load_rgba(pack.files[a['id']],a['size'])
        if layer.size!=(w,h):
            scaled.append(a['id']);layer=layer.resize((w,h),Image.Resampling.NEAREST if a['filter']=='nearest' else Image.Resampling.BILINEAR)
        if l.get('opacity',1)!=1:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*l['opacity'])))
        im.alpha_composite(layer,(x,y))
    geometry=preflight(m);coverage=pixel_coverage(im)
    report=dict(kind='assembled-clean-environment',project=pack.project,scene_id=m['id'],scene_sha256=hashlib.sha256((pack.root/'scene.json').read_bytes()).hexdigest(),asset_sha256={k:hashlib.sha256(v).hexdigest() for k,v in pack.files.items()},geometry=geometry,pixel_coverage=coverage,scaled_layers=scaled,structural_pass=geometry['layout_preflight_pass'] and coverage['complete_native_coverage'],creative_acceptance=False,visual_review_required=True,production_navigation=False,notice='Clean stationary layer assembly, no dynamic props, actors or ambient layers. Technical coverage is not artistic quality. Inspect composition, architecture, scale and actual runtime separately.')
    return report,im


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--concept',type=Path);g.add_argument('--scene',type=Path);p.add_argument('--preview',type=Path,help='optional new native PNG, never overwrites input');p.add_argument('--report',type=Path,help='optional new JSON report')
    a=p.parse_args();outputs=[o.resolve() for o in (a.preview,a.report) if o is not None]
    if len(set(outputs))!=len(outputs) or any(o.exists() for o in outputs):raise ValueError('Use new distinct output paths')
    report,image=review_concept(a.concept) if a.concept else review_scene(a.scene)
    if a.preview:
        with a.preview.open('xb') as f:image.save(f,format='PNG')
        report['preview_sha256']=hashlib.sha256(a.preview.read_bytes()).hexdigest()
    raw=json.dumps(report,indent=2)+'\n'
    if a.report:
        with a.report.open('x',encoding='utf-8') as f:f.write(raw)
    print(raw,end='');return 0 if report['structural_pass'] else 1

if __name__=='__main__':raise SystemExit(main())
