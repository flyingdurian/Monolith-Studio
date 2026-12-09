"""Verify and launch a separately pinned CHARACTER-01 native seated artwork review."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from run_cutaway_review import verify_cutaway
ROOT=Path(__file__).resolve().parent
BASE_REVIEW='763b1804bd9878796e59014fce86c518fb1657bd535c5b231866648d19bab09f'
ORIGINAL='734bc860b4a0b334156f91549e72a9d5ed4858cb1a5ec85f159443db078a1527'
SCENE='f1ac9ea65977abca5c328073aa3ba9de8cf08aabcb48a261621d70e91ee99d1f'
POSE='0dc49b6154ee2b8200971266a451d3dd6916a24726ff761130b2574595f65b10'
CONTACT='4f14632018b1fca7b63a90d11ee506bfc44431cd859d0f7296c5816388fed88e'
DETAIL_BASE='bf68878761056add0757c3c1a04659d7a296c80452625378ff2983af6ba71836'
CHAIR='33398becf58ea87c43ad30a03908989e5a4002c4e6d1d0115487d8c8af89c869'
OVERVIEW_CHAIR='08d681531807c270b2fb2aa4fe5ccf47b98b2a495a7503b82a941ce08a18a42c'
IDENTITY=dict(kind='character01-detail-review',base_review_sha256=BASE_REVIEW,source_sha256=ORIGINAL,pose_sha256=POSE,contact_sha256=CONTACT,scene_sha256=SCENE,empty_default=True,overview_pose=False)
def verify_character(root):
    root=Path(root).resolve();m=verify_cutaway(root)
    if m.get('character01_review')!=IDENTITY or 'interaction_review' in m:raise ValueError('Invalid CHARACTER-01 review identity')
    pins={'catalog/office-1/base.png':DETAIL_BASE,'catalog/office-1/chair-foreground.png':CHAIR,'art-source/overview-chair-foreground.png':OVERVIEW_CHAIR,'catalog/office-1/scene.json':SCENE,'catalog/office-1/character01-seated.png':POSE,'catalog/office-1/character01-contact.png':CONTACT,'art-source/CHARACTER-01-original.png':ORIGINAL}
    for path,h in pins.items():
        if m['files'].get(path,{}).get('sha256')!=h:raise ValueError('Exact character or environment pin missing: '+path)
    for path in ('run_character01_review.py','art-source/prepare_character01.py','art-source/CHARACTER-01-evidence.json','art-source/CHARACTER-01-occupied-native.png','art-source/CHARACTER-01-empty-native.png'):
        if path not in m['files']:raise ValueError('Missing review source or proof: '+path)
    s=json.loads((root/'catalog/office-1/scene.json').read_bytes());c=json.loads((root/'catalog/rooms.json').read_bytes());e=json.loads((root/'art-source/CHARACTER-01-evidence.json').read_bytes())
    if c['rooms']['office-1']['scene_sha256']!=SCENE or any(x.get('pose_previews') for x in c['overviews'].values()) or s['review_pose'].get('empty_default') is not True or s['actors'][0]['role']!='lead' or e['creative_acceptance'] or e['activity_telemetry'] or e['overview_pose'] or e['standing_asset']:raise ValueError('Invalid single-pose review, no inferred activity')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_character(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('CHARACTER-01 review verification failed: '+str(e)) from None
    print('CHARACTER-01 seated artwork private offline review integrity checked. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project','flyingdurian/Monolith-Studio','--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
