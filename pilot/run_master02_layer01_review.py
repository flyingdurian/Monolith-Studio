"""Start the exact, revision-pinned lower-1 art-only review. Standard library only."""
import argparse,hashlib,subprocess,sys
from pathlib import Path
from run_master02_review import verify_master02,PROJECT,NAME

ROOT=Path(__file__).resolve().parent
BASE='6082784d14b8ba0d3d02cec060e8280edd6c229e91ad31514473401950be325e'
DELIVERY='20d1bf3283bb3e92c82a4b4948405117059698f258342850afa1d2c82219a894'
MANIFEST='a8efe93f7b8b966c43b1213261a149acfb40f996178f600efba61c08351932c1'
LAYER='art-source/master-layer-01'
ARCHIVE='art-source/ART-MASTER-LAYER-01.zip'
def verify_layer01(root):
    root=Path(root).resolve();m=verify_master02(root)
    r=m.get('master02_layer01',{})
    expected=dict(kind='lower-1-art-comparison',base_review_sha256=BASE,delivery_sha256=DELIVERY,
                  manifest_sha256=MANIFEST,project=PROJECT,creative_acceptance=False,production_navigation=False)
    if r!=expected:raise ValueError('Invalid layer-01 review identity')
    if m['files'].get(ARCHIVE)!={'bytes':3042078,'sha256':DELIVERY} or m['files'].get(LAYER+'/manifest.json',{}).get('sha256')!=MANIFEST:
        raise ValueError('Exact private delivery missing')
    sys.path.insert(0,str(root/'pilot'))
    try:
        from master02_layer01 import load_layer01
        load_layer01(root/LAYER)
    finally:sys.path.pop(0)
    return m
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_layer01(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Layer-01 review verification failed: '+str(e)) from None
    print('MASTER-LAYER-01 — private workstation art comparison; no live occupancy. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project',PROJECT,'--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--master02-source',str(ROOT/NAME),'--master02-layer01',str(ROOT/LAYER),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))
if __name__=='__main__':main()
