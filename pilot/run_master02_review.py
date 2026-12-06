"""Verify and start the explicit approved Master 02 reference review."""
import argparse,hashlib,subprocess,sys
from pathlib import Path
from run_character01_review import verify_character

ROOT=Path(__file__).resolve().parent
PROJECT='flyingdurian/stickman-vancouver'
BASE='c63bdee86f6a39af9642ed3393701716506bf447db204d04fdeb6b77234a908b'
SOURCE='a7ea4ab8987891bbf2a4b3b50f0b22284de558831d83a8296b7c100b2c2775a2'
NAME='art-source/ART-MASTER-BASE-02-approved-visual-master.png'

def verify_master02(root):
    root=Path(root).resolve();m=verify_character(root)
    ref=m.get('master02_reference',{})
    if ref.get('kind')!='approved-source-only' or ref.get('base_review_sha256')!=BASE or ref.get('source_sha256')!=SOURCE or ref.get('project')!=PROJECT or ref.get('layered_slice') is not False:
        raise ValueError('Invalid Master 02 reference identity')
    if m['files'].get(NAME)!={'bytes':2612694,'sha256':SOURCE} or 'run_master02_review.py' not in m['files']:
        raise ValueError('Exact approved PNG or launcher missing')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    try:m=verify_master02(ROOT)
    except (OSError,ValueError,KeyError,TypeError) as e:raise SystemExit('Master 02 review verification failed: '+str(e)) from None
    print('MASTER-REFERENCE-02 — private approved source reference; production layers pending. Source: '+m['source_revision'],flush=True)
    if a.verify_only:return
    cmd=[sys.executable,'-B',str(ROOT/'pilot/launch.py'),'--offline','--initial-project',PROJECT,'--scene-pack',str(ROOT/'headquarters'),'--room-catalog',str(ROOT/'catalog/rooms.json'),'--master02-source',str(ROOT/NAME),'--data-dir',str(ROOT/'local-data')]
    if a.no_browser:cmd.append('--no-browser')
    raise SystemExit(subprocess.call(cmd,cwd=ROOT/'pilot'))

if __name__=='__main__':main()
