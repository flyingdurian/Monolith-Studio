"""Verify and launch the separate developer-authored floor cutaway review."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from run_pose_review import verify_pose
from run_overview_review import BASE_ROOMS,SOURCE_PINS
ROOT=Path(__file__).resolve().parent
BASE_OVERVIEW='9aa61db252ec282acbd0f86a4647f06ff7c79b3e473932c3a42d16715db1bbe4'
SHEET_SHA='ce091ec9b3f4490ea38b29b19a630720af2fe4597febef9cf0b47f85318f4fce'
CROPS={'floor-1':'038f98a7568336c9e9c58160497c23d1ccd8f4b97ac5bf05453dc04a8028deb3','floor-2':'1d95a3eb9c3f9ae4473eed161a68785b7a7257230745c962f8bb977d513fff0d'}

def verify_cutaway(root):
    root=Path(root).resolve();m=verify_pose(root)
    expected=dict(kind='master-cutaway-01',base_rooms_sha256=BASE_ROOMS,source_plate_hashes=SOURCE_PINS,catalog='catalog/rooms.json',authored_cutaway_count=2)
    if m.get('overview_review')!=expected or m.get('cutaway_review')!=dict(base_overview_sha256=BASE_OVERVIEW,source_sheet_sha256=SHEET_SHA,crop_hashes=CROPS):raise ValueError('Invalid cutaway review identity')
    pins={**{'source-plates/'+n:d for n,d in SOURCE_PINS.items()},'source-plates/cutaway-sheet.png':SHEET_SHA,**{'catalog/cutaway-'+f+'/base.png':d for f,d in CROPS.items()}}
    for name,digest in pins.items():
        if m['files'].get(name,{}).get('sha256')!=digest:raise ValueError('Missing exact source/texture: '+name)
    if not {'catalog/rooms.json','catalog/cutaway-verification.json','run_cutaway_review.py','art-source/prepare_cutaways.py'}<=set(m['files']):raise ValueError('Missing cutaway ledger')
    for base in ('catalog','source-plates','art-source'):
        for p in (root/base).rglob('*'):
            if p.is_file() and (p.is_symlink() or p.relative_to(root).as_posix() not in m['files']):raise ValueError('Unexpected cutaway file: '+str(p.relative_to(root)))
    catalog=json.loads((root/'catalog/rooms.json').read_bytes())
    if catalog.get('project')!='flyingdurian/stickman-vancouver' or set(catalog.get('rooms',{}))!={'floor-1-hub','floor-2-hub','office-1'} or set(catalog.get('overviews',{}))!=set(CROPS) or catalog.get('preferred_view')!='master':raise ValueError('Expected exact cutaway program')
    for floor,digest in CROPS.items():
        e=catalog['overviews'][floor];path=root/'catalog'/('cutaway-'+floor)/'scene.json'
        if e['directory']!='cutaway-'+floor or hashlib.sha256(path.read_bytes()).hexdigest()!=e['scene_sha256']:raise ValueError('Cutaway scene pin mismatch')
        s=json.loads(path.read_bytes())
        if s['id']!='cutaway-'+floor or s['assets'][0]['sha256']!=digest or s['actors'] or s['walkable'] or s['navigation']['nodes'] or s['navigation']['edges']:raise ValueError('Invalid character-free cutaway')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_cutaway(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Cutaway review verification failed: '+str(e)) from None
    print('MASTER-CUTAWAY-01 private offline review integrity checked. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project','flyingdurian/Monolith-Studio','--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
