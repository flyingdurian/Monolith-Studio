"""Developer-side deterministic build from immutable ROOMS-01 and three painterly masters."""
import argparse,hashlib,json,re,shutil,tempfile,zipfile
from pathlib import Path,PurePosixPath
from review_bundle import RUNTIME,write_deterministic_zip
from run_overview_review import verify_overview,BASE_ROOMS,SOURCE_PINS
from run_pose_review import verify_pose
from tools.prepare_identity_rooms import build as prepare
from studio_directory import RoomCatalog
ROOT=Path(__file__).resolve().parent
PREFIX='Monolith-Seated-Review/'
def sha(data):return hashlib.sha256(data).hexdigest()
def build(base,sources,output,revision):
    base,sources,output=map(Path,(base,sources,output))
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('Exact source revision required')
    if output.exists():raise ValueError('Immutable output already exists')
    if sha(base.read_bytes())!=BASE_ROOMS:raise ValueError('Exact ROOMS-01 base archive required')
    for name,digest in SOURCE_PINS.items():
        if sha((sources/name).read_bytes())!=digest:raise ValueError('Exact painterly source required: '+name)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp,zipfile.ZipFile(base) as z:
        if z.testzip() is not None:raise ValueError('Base ZIP integrity')
        m=json.loads(z.read(PREFIX+'bundle.json'));names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={PREFIX+x for x in m['files']}|{PREFIX+'bundle.json'}:raise ValueError('Base member ledger')
        root=Path(tmp)/'Monolith-Overview-Review';root.mkdir()
        for name,row in m['files'].items():
            rel=PurePosixPath(name);raw=z.read(PREFIX+name)
            if rel.is_absolute() or '..' in rel.parts or '\\' in name or len(raw)!=row['bytes'] or sha(raw)!=row['sha256']:raise ValueError('Invalid base member '+name)
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        (root/'bundle.json').write_bytes(z.read(PREFIX+'bundle.json'));verify_pose(root)
        for name in RUNTIME:
            p=root/'pilot'/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,p)
        for name in ('run_review.py','run_pose_review.py','run_overview_review.py'):shutil.copyfile(ROOT/name,root/name)
        project=json.loads((ROOT/'seed.json').read_text());prepare(sources,root/'catalog',project);RoomCatalog(root/'catalog/rooms.json').program(project)
        (root/'source-plates').mkdir();(root/'art-source').mkdir()
        for name in SOURCE_PINS:shutil.copyfile(sources/name,root/'source-plates'/name)
        shutil.copyfile(ROOT/'tools/prepare_identity_rooms.py',root/'art-source/prepare_identity_rooms.py')
        (root/'Launch-Windows.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_overview_review.py\r\ngoto end\r\n:fallback\r\npython run_overview_review.py\r\n:end\r\nif errorlevel 1 pause\r\n')
        (root/'README.txt').write_text('MONOLITH STUDIO — MASTER-OVERVIEW-01 PRIVATE OFFLINE REVIEW\n\nExtract the complete folder. Windows: Launch-Windows.cmd; macOS/Linux: python3 run_overview_review.py. Python 3.10+ and existing browser only. Close older review on port 19001. All art production and validation were developer-side; no software/credit purchase or creative Director technical test required.\n\nOriginal Monolith headquarters and seated pose remain exact. Select Stickman Vancouver: both floors open in the master view by default. All configured work records are visible at once; choose a single floor or open a room. Three painterly detail rooms have actual source-based identity overlays, not separate furniture or authored character poses. All other rooms are pending. Both floor overview maps are explicit schematic allocation views, NOT the requested finished illustrated dollhouse cutaways. No fabricated occupancy, live activity or movement. Original plate source images and editable region metadata retained. Generated work checklist removed to avoid false work claims. No accepted artwork, production navigation, or verified production release.\n\npython3 run_overview_review.py --verify-only checks local integrity without creating a DB. The launcher starts the existing offline application; no GitHub sync, no credentials. Local data only on startup. Compare published ZIP checksum separately. No redistribution of private artwork.\n',encoding='utf-8')
        files={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='bundle.json'}
        m.update(source_revision=revision,files=files,overview_review=dict(kind='master-overview-01',base_rooms_sha256=BASE_ROOMS,source_plate_hashes=SOURCE_PINS,catalog='catalog/rooms.json',authored_cutaway_count=0));(root/'bundle.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8');verify_overview(root)
        staged=Path(tmp)/'review.zip';write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as out:
            if out.testzip() is not None:raise ValueError('Output CRC failure')
        staged.replace(output)
    return dict(bytes=output.stat().st_size,sha256=sha(output.read_bytes()),members=len(files)+1,revision=revision)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--sources',required=True);p.add_argument('--output',required=True);p.add_argument('--revision',required=True);a=p.parse_args();print(json.dumps(build(a.base,a.sources,a.output,a.revision),indent=2))
