"""Build private review deterministically from exact MASTER-CUTAWAY-01."""
import argparse,hashlib,json,re,shutil,tempfile,zipfile
from pathlib import Path,PurePosixPath
from review_bundle import RUNTIME,write_deterministic_zip
from run_cutaway_review import verify_cutaway
from run_room_interaction_review import verify_interaction,BASE_CUTAWAY,CHAIR,OVERVIEW_CHAIR,SCENE
from tools.prepare_room_interaction import prepare
from studio_directory import RoomCatalog
ROOT=Path(__file__).resolve().parent
PREFIX='Monolith-Cutaway-Review/'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def build(base,output,revision):
    base,output=map(Path,(base,output))
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('Exact source revision required')
    if output.exists() or sha(base.read_bytes())!=BASE_CUTAWAY:raise ValueError('Exact prior package and fresh output required')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp,zipfile.ZipFile(base) as z:
        if z.testzip() is not None:raise ValueError('Base ZIP integrity')
        m=json.loads(z.read(PREFIX+'bundle.json'));names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={PREFIX+x for x in m['files']}|{PREFIX+'bundle.json'}:raise ValueError('Base member ledger')
        root=Path(tmp)/'Monolith-Room-Interaction-Review';root.mkdir()
        for name,row in m['files'].items():
            rel=PurePosixPath(name);raw=z.read(PREFIX+name)
            if rel.is_absolute() or '..' in rel.parts or '\\' in name or len(raw)!=row['bytes'] or sha(raw)!=row['sha256']:raise ValueError('Invalid base member '+name)
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        (root/'bundle.json').write_bytes(z.read(PREFIX+'bundle.json'));verify_cutaway(root)
        for name in RUNTIME:shutil.copyfile(ROOT/name,root/'pilot'/name)
        shutil.copyfile(ROOT/'run_room_interaction_review.py',root/'run_room_interaction_review.py');shutil.copyfile(ROOT/'tools/prepare_room_interaction.py',root/'art-source/prepare_room_interaction.py');prepare(root)
        RoomCatalog(root/'catalog/rooms.json').program(json.loads((ROOT/'seed.json').read_text()))
        (root/'Launch-Windows.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_room_interaction_review.py\r\ngoto end\r\n:fallback\r\npython run_room_interaction_review.py\r\n:end\r\nif errorlevel 1 pause\r\n')
        (root/'README.txt').write_text('MONOLITH STUDIO — ROOM-INTERACTION-READY-01 PRIVATE OFFLINE REVIEW\n\nPreserves approved-scope native floor cutaways and all previous detailed base textures, original Monolith HQ and seated Director. In Stickman room view, Location in floor overview displays the exact native crop of the mapped region, open by default where detailed artwork is pending. Existing detailed rooms remain separate perspectives; no physical equivalence claimed. Lead office has exact-source chair foreground preparation, with separate editable polygons and cutaway support mask. The original chair remains painted into the base; no hidden surfaces, actual new character or seated pose claimed. A stationary independently authored pose may be compared in a single-role catalog room when actual art is received, scoped to its workstation. No live activity, actual transport, navigation or work mutation.\n\nOffline review only. Extract complete package. Windows Launch-Windows.cmd; macOS/Linux python3 run_room_interaction_review.py. Verify-only checks integrity without data creation. No external credits or purchases. Development team owns validation; no Director technical task.\n',encoding='utf-8')
        files={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='bundle.json'}
        m.update(source_revision=revision,files=files,interaction_review=dict(kind='room-interaction-ready-01',base_cutaway_sha256=BASE_CUTAWAY,office='office-1',foreground_sha256=CHAIR,overview_foreground_sha256=OVERVIEW_CHAIR,scene_sha256=SCENE,actual_pose=False));(root/'bundle.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8');verify_interaction(root)
        staged=Path(tmp)/'review.zip';write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as out:
            if out.testzip() is not None:raise ValueError('Output CRC failure')
        staged.replace(output)
    return dict(bytes=output.stat().st_size,sha256=sha(output.read_bytes()),members=len(files)+1,revision=revision)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--output',required=True);p.add_argument('--revision',required=True);a=p.parse_args();print(json.dumps(build(a.base,a.output,a.revision),indent=2))
