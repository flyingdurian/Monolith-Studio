"""Build the exact SEATED-01 diagnostic from immutable original review and Art archive.
Do not execute the artist's scripts; no private art in repository or CI.
"""
import argparse, hashlib, json, re, tempfile, zipfile
from pathlib import Path, PurePosixPath
from review_bundle import RUNTIME,write_deterministic_zip
from scene_pack import ScenePack
from art_decisions import check_runtime_pack
from run_pose_review import BASE, SEATED, PROJECT, PINS, verify_pose
ROOT=Path(__file__).resolve().parent
PREFIX='Monolith-Internal-Review/'
BASE_SCENE='1b15773d6960c82debb3ed5f988f127bc2a0dc45d91dd3517e76ad0c90c49158'
POSE_MANIFEST='f136cb817cd65948feffed1defc1794877a0f5c601478d1779c1e2abc2d3fa76'

def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)

def write(root,path,data):
    rel=PurePosixPath(path);check(not rel.is_absolute() and '..' not in rel.parts and '\\' not in path,'Unsafe output path');p=root.joinpath(*rel.parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)

def build(base,seat,output,revision):
    check(isinstance(revision,str) and re.fullmatch(r'[0-9a-f]{40}',revision),'Exact source revision required')
    base,seat,output=map(Path,(base,seat,output));check(not output.exists(),'Immutable output exists')
    check(sha(base.read_bytes())==BASE and sha(seat.read_bytes())==SEATED,'Exact original archive pins required')
    with tempfile.TemporaryDirectory(dir=output.resolve().parent) as tmp,zipfile.ZipFile(base) as b,zipfile.ZipFile(seat) as s:
        check(b.testzip() is None and s.testzip() is None,'ZIP integrity failure')
        check(len(b.namelist())==len(set(b.namelist())) and len(s.namelist())==len(set(s.namelist())),'Duplicate archive names')
        bm=json.loads(b.read(PREFIX+'bundle.json'));check(set(b.namelist())=={PREFIX+k for k in bm['files']}|{PREFIX+'bundle.json'},'Base manifest mismatch')
        for name,row in bm['files'].items():
            raw=b.read(PREFIX+name);check(len(raw)==row['bytes'] and sha(raw)==row['sha256'],'Base member mismatch '+name)
        raw=s.read('manifest.json');check(sha(raw)==POSE_MANIFEST,'Pose manifest pin');sm=json.loads(raw);files={f['path']:f for f in sm['files']};check(len(files)==23 and set(files)|{'manifest.json'}==set(s.namelist()),'Pose manifest membership')
        for name,row in files.items():
            raw=s.read(name);check(len(raw)==row['bytes'] and sha(raw)==row['sha256'],'Pose member mismatch '+name)
        fragment=json.loads(s.read('review-pose.json'));raw=b.read(PREFIX+'headquarters/scene.json');check(sha(raw)==BASE_SCENE==fragment['base_scene_sha256'] and raw==s.read('reference/runtime-scene.json'),'Exact scene reference required');scene=json.loads(raw)
        check(scene['id']==fragment['base_scene_id'] and len(scene['assets'])==32 and 'review_pose' not in scene,'Original scene mismatch')
        root=Path(tmp)/'Monolith-Seated-Review';root.mkdir();hq=root/'headquarters';hq.mkdir()
        for a in scene['assets']:
            raw=b.read(PREFIX+'headquarters/'+a['path']);check(sha(raw)==a['sha256'],'Base texture mismatch');write(hq,a['path'],raw)
        check(len(fragment['assets'])==2,'Exactly two new pose textures required')
        for a in fragment['assets']:
            raw=s.read(fragment['asset_source_paths'][a['id']]);check(sha(raw)==a['sha256']==PINS.get('headquarters/'+a['path']),'Exact pose texture mismatch');write(hq,a['path'],raw)
        scene['assets']+=fragment['assets'];scene['review_pose']=fragment['review_pose'];write(hq,'scene.json',(json.dumps(scene,indent=2)+'\n').encode());write(hq,'review-evidence.json',b.read(PREFIX+'headquarters/review-evidence.json'))
        pack=ScenePack(hq);check_runtime_pack(pack);check(len(pack.files)==34 and pack.project==PROJECT,'Pose pack mismatch')
        for name in RUNTIME:write(root,'pilot/'+name,(ROOT/name).read_bytes())
        for name in ('run_review.py','run_pose_review.py'):write(root,name,(ROOT/name).read_bytes())
        write(root,'Launch-Windows.cmd',b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_pose_review.py\r\ngoto end\r\n:fallback\r\npython run_pose_review.py\r\n:end\r\nif errorlevel 1 pause\r\n')
        write(root,'README.txt',b'MONOLITH STUDIO - SEATED-01 + ROOM DIRECTORY PRIVATE DIAGNOSTIC\n\nExtract this entire folder. Close any older review (port 19001). Windows: Launch-Windows.cmd. macOS/Linux: python3 run_pose_review.py. Python 3.10+ and a browser; no paid service or packages. Use the Seated pose (review only) button; Restore standing pose returns the original. Ambient rain and evidence indicators remain. No atelier in this separate diagnostic; ART-G-01 is unchanged.\n\nSwitch Project to STICKMAN: VANCOUVER to inspect the approved ten-agent two-floor program. Seven configured specialist roles, three reserved offices and the separate Director office reflect the packaged baseline, not live membership. Select a floor/room and Inspect assigned work for its recorded role; pending room art has no placeholder avatar or illustrated office. No Stickman room artwork is included. Room selection changes the view, never moves agents or changes their status.\n\nThis is a static artwork comparison, NOT live agent activity, movement, accepted artwork, or a verified application release. The normal release identity remains unidentified-local-runtime. The launcher checks manifest consistency before launch; compare the published ZIP hash separately. python3 run_pose_review.py --verify-only checks integrity. Local data is created on start; no previous task database or credentials included. Do not redistribute private art.\n')
        fs={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(root.rglob('*')) if p.is_file()}
        m=dict(version='1.0',project=PROJECT,source_revision=revision,creative_status='review-only',offline=True,production_navigation=False,diagnostic_kind='seated-01',base_review_sha256=BASE,pose_archive_sha256=SEATED,files=fs)
        write(root,'bundle.json',(json.dumps(m,indent=2)+'\n').encode());verify_pose(root)
        staged=Path(tmp)/'review.zip';write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as result:check(result.testzip() is None,'Output integrity')
        staged.replace(output)
    return dict(path=str(output),sha256=sha(output.read_bytes()),bytes=output.stat().st_size,files=len(fs)+1,textures=34,source_revision=revision)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--seat',required=True);p.add_argument('--output',required=True);p.add_argument('--revision',required=True);a=p.parse_args();print(json.dumps(build(a.base,a.seat,a.output,a.revision),indent=2))
if __name__=='__main__':main()
