"""Start a separate review-only original-HQ seated comparison after integrity checks."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from run_review import verify

ROOT=Path(__file__).resolve().parent
PROJECT='flyingdurian/Monolith-Studio'
BASE='b5a44e2bc2cd03e75be528f0c8329125c03e85c21564b0ffa818cc48d22f42d6'
SEATED='583cc95e99792f708509c544311715191099061ee94c31d244ba975c9cabf699'
SCENE_SHA='f272828dc6c4ea7370e0dd8ae229a7f46acd5111b0e51426103f90cf23781cbb'
PINS={'headquarters/textures/creative-director-seated.png':'1b9f9f1af5fcaeda6732bcbf451c6f6338c0a387a9d1570b430b04b33c883173','headquarters/textures/director-desktop-occupied-occlusion.png':'7c6a2ba154753f32208ca72066e7a63807e3c7079cba60d495df0fdfff14b28c'}

def verify_pose(root):
    root=Path(root);m=verify(root)
    if (m.get('diagnostic_kind')!='seated-01' or m.get('base_review_sha256')!=BASE or m.get('pose_archive_sha256')!=SEATED or m.get('atelier_preview') or m.get('atelier_candidate')):
        raise ValueError('Expected exact standalone seated comparison, no atelier')
    for path,digest in PINS.items():
        if m['files'].get(path,{}).get('sha256')!=digest:raise ValueError('Exact seated asset required: '+path)
    raw=(root/'headquarters/scene.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SCENE_SHA:raise ValueError('Exact candidate scene required')
    scene=json.loads(raw)
    pose=scene.get('review_pose',{})
    if scene.get('project')!=PROJECT or scene.get('review_mode')!='static-internal' or pose.get('actor')!='creative-director' or pose.get('asset')!='creative-director-seated-01' or scene.get('walkable') or scene.get('navigation',{}).get('nodes') or 'review_workstations' in scene:
        raise ValueError('Invalid seated comparison configuration')
    if 'run_pose_review.py' not in m['files']:raise ValueError('Missing diagnostic launcher ledger')
    return m

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify-only',action='store_true');parser.add_argument('--no-browser',action='store_true');args=parser.parse_args()
    try:m=verify_pose(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Seated diagnostic verification failed: '+str(e)) from None
    print('Seated-01 integrity checked; separate review-only diagnostic, not a verified production release.\nManifest-declared source revision: '+m['source_revision'],flush=True)
    if args.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project',PROJECT,'--scene-pack',str(ROOT/'headquarters'),'--data-dir',str(ROOT/'local-data')]
    if args.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
