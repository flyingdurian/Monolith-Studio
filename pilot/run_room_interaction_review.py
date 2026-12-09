"""Verify and launch the private exact-source room interaction review."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from run_cutaway_review import verify_cutaway
ROOT=Path(__file__).resolve().parent
BASE_CUTAWAY='fbb082199e5f145900e6c4d64358748cc517e3ef19061723e1eff96caeb58a1e'
DETAIL_BASE='bf68878761056add0757c3c1a04659d7a296c80452625378ff2983af6ba71836'
CHAIR='33398becf58ea87c43ad30a03908989e5a4002c4e6d1d0115487d8c8af89c869'
OVERVIEW_CHAIR='08d681531807c270b2fb2aa4fe5ccf47b98b2a495a7503b82a941ce08a18a42c'
SCENE='09879a093b914fcd7b776c1708b661f30ca1066b1079d4056e1062b4371e816d'

def verify_interaction(root):
    root=Path(root).resolve();m=verify_cutaway(root)
    expected=dict(kind='room-interaction-ready-01',base_cutaway_sha256=BASE_CUTAWAY,office='office-1',foreground_sha256=CHAIR,overview_foreground_sha256=OVERVIEW_CHAIR,scene_sha256=SCENE,actual_pose=False)
    if m.get('interaction_review')!=expected:raise ValueError('Invalid interaction review identity')
    pins={'catalog/office-1/base.png':DETAIL_BASE,'catalog/office-1/chair-foreground.png':CHAIR,'catalog/office-1/scene.json':SCENE,'art-source/overview-chair-foreground.png':OVERVIEW_CHAIR}
    for name,h in pins.items():
        if m['files'].get(name,{}).get('sha256')!=h:raise ValueError('Missing exact interaction asset '+name)
    if not {'run_room_interaction_review.py','art-source/prepare_room_interaction.py','art-source/room-interaction-evidence.json'}<=set(m['files']):raise ValueError('Missing interaction source or evidence')
    s=json.loads((root/'catalog/office-1/scene.json').read_bytes());c=json.loads((root/'catalog/rooms.json').read_bytes());e=json.loads((root/'art-source/room-interaction-evidence.json').read_bytes())
    if c['rooms']['office-1']['scene_sha256']!=SCENE or s['actors'] or 'review_pose' in s or s['layers'][-1]!=dict(asset='chair-foreground',rect=[1058,394,183,185],z=450) or e['standing_or_seated_character'] or e['seat_anchor_verified'] or e['physical_equivalence_verified'] or not e['detail']['reconstruction_exact'] or not e['overview']['reconstruction_exact']:raise ValueError('Prepared foreground is not a seated pose candidate')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_interaction(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Room interaction review verification failed: '+str(e)) from None
    print('ROOM-INTERACTION-READY-01 private offline review integrity checked. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project','flyingdurian/Monolith-Studio','--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
