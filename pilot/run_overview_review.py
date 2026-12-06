"""Verify and launch the private master-overview and painterly room inspection candidate."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from run_pose_review import verify_pose
ROOT=Path(__file__).resolve().parent
BASE_ROOMS='591b72f5ee8ac0be7ac2705fc4552e0f6292006c46b89bc755932266019abf64'
SOURCE_PINS={'stickman_vancouver_studio_hub.png':'de8f98ddcca86e16bd287f56a404933adfbc487aac934a0b3869bdbbbd1fd2e5','rainy_night_collaboration_hub.png':'89e2921f49515f40de8521106f013e370671297b8212810737951076126aee29','stickman_vancouver_lead_developer_office.png':'5bd7763dea37d70da57b0d37e5bf46800fcc54fee880808693f447c1f8aaf1fc'}
def verify_overview(root):
    root=Path(root).resolve();m=verify_pose(root);o=m.get('overview_review')
    if o!={'kind':'master-overview-01','base_rooms_sha256':BASE_ROOMS,'source_plate_hashes':SOURCE_PINS,'catalog':'catalog/rooms.json','authored_cutaway_count':0}:raise ValueError('Invalid overview diagnostic identity')
    if not {'catalog/rooms.json','run_overview_review.py','catalog/verification.json'}<=set(m['files']):raise ValueError('Missing overview ledger')
    for name,digest in SOURCE_PINS.items():
        if m['files'].get('source-plates/'+name,{}).get('sha256')!=digest:raise ValueError('Exact original plate required: '+name)
    for base in ('catalog','source-plates','art-source'):
        for p in (root/base).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and (p.is_symlink() or p.relative_to(root).as_posix() not in m['files']):raise ValueError('Unexpected overview file: '+str(p.relative_to(root)))
    catalog=json.loads((root/'catalog/rooms.json').read_bytes())
    if catalog.get('project')!='flyingdurian/stickman-vancouver' or set(catalog.get('rooms',{}))!={'floor-1-hub','floor-2-hub','office-1'} or catalog.get('overviews') or catalog.get('preferred_view')!='master':raise ValueError('Exact painterly room review program required')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_overview(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Overview review verification failed: '+str(e)) from None
    print('MASTER-OVERVIEW-01 private offline review integrity checked. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project','flyingdurian/Monolith-Studio','--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
