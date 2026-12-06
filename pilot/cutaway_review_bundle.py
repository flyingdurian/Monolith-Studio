"""Deterministic offline cutaway review from exact prior package and native sheet."""
import argparse,hashlib,json,re,shutil,tempfile,zipfile
from pathlib import Path,PurePosixPath
from review_bundle import RUNTIME,write_deterministic_zip
from run_overview_review import verify_overview,BASE_ROOMS,SOURCE_PINS
from run_cutaway_review import verify_cutaway,BASE_OVERVIEW,SHEET_SHA,CROPS
from tools.prepare_cutaways import prepare
from studio_directory import RoomCatalog
ROOT=Path(__file__).resolve().parent
PREFIX='Monolith-Overview-Review/'
def sha(data):return hashlib.sha256(data).hexdigest()
def build(base,sheet,output,revision):
    base,sheet,output=map(Path,(base,sheet,output))
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('Exact source revision required')
    if output.exists():raise ValueError('Immutable output already exists')
    if sha(base.read_bytes())!=BASE_OVERVIEW or sha(sheet.read_bytes())!=SHEET_SHA:raise ValueError('Exact base archive and source sheet required')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp,zipfile.ZipFile(base) as z:
        if z.testzip() is not None:raise ValueError('Base ZIP integrity')
        m=json.loads(z.read(PREFIX+'bundle.json'));names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={PREFIX+x for x in m['files']}|{PREFIX+'bundle.json'}:raise ValueError('Base member ledger')
        root=Path(tmp)/'Monolith-Cutaway-Review';root.mkdir()
        for name,row in m['files'].items():
            rel=PurePosixPath(name);raw=z.read(PREFIX+name)
            if rel.is_absolute() or '..' in rel.parts or '\\' in name or len(raw)!=row['bytes'] or sha(raw)!=row['sha256']:raise ValueError('Invalid base member '+name)
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        (root/'bundle.json').write_bytes(z.read(PREFIX+'bundle.json'));verify_overview(root)
        for name in RUNTIME:shutil.copyfile(ROOT/name,root/'pilot'/name)
        shutil.copyfile(ROOT/'run_cutaway_review.py',root/'run_cutaway_review.py')
        shutil.copyfile(ROOT/'tools/prepare_cutaways.py',root/'art-source/prepare_cutaways.py')
        shutil.copyfile(sheet,root/'source-plates/cutaway-sheet.png')
        prepare(sheet,root/'catalog/rooms.json')
        project=json.loads((ROOT/'seed.json').read_text());RoomCatalog(root/'catalog/rooms.json').program(project)
        (root/'Launch-Windows.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_cutaway_review.py\r\ngoto end\r\n:fallback\r\npython run_cutaway_review.py\r\n:end\r\nif errorlevel 1 pause\r\n')
        (root/'README.txt').write_text('MONOLITH STUDIO — MASTER-CUTAWAY-01 PRIVATE OFFLINE REVIEW\n\nOriginal Monolith HQ and seated pose preserved; three painterly detail rooms with reusable identity surfaces preserved. Stickman Vancouver opens to two native illustrated floor cutaways (five agent offices each, separate Director, reception, lounge, meeting, upstairs break/kitchen). All 17 planned inspection regions are mapped to the visible art. The actual source sheet is retained, divider rows excluded without rescaling or repainting. Room identities and recorded work summaries are runtime UI. No characters, live presence, animation, physical clearance or exact spatial equivalence between cutaways and detailed rooms is claimed. Nine additional agent rooms and other detailed scenes are pending. All art review-only; no production acceptance.\n\nExtract complete package. Windows Launch-Windows.cmd; macOS/Linux python3 run_cutaway_review.py. Verify-only checks local integrity without data creation. Offline only; no credentials, external credits or paid tools. Developer team handles validation; Director need only review creative appearance if desired. No private redistribution.\n',encoding='utf-8')
        files={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='bundle.json'}
        m.update(source_revision=revision,files=files,overview_review=dict(kind='master-cutaway-01',base_rooms_sha256=BASE_ROOMS,source_plate_hashes=SOURCE_PINS,catalog='catalog/rooms.json',authored_cutaway_count=2),cutaway_review=dict(base_overview_sha256=BASE_OVERVIEW,source_sheet_sha256=SHEET_SHA,crop_hashes=CROPS));(root/'bundle.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8');verify_cutaway(root)
        staged=Path(tmp)/'review.zip';write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as out:
            if out.testzip() is not None:raise ValueError('Output CRC failure')
        staged.replace(output)
    return dict(bytes=output.stat().st_size,sha256=sha(output.read_bytes()),members=len(files)+1,revision=revision)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--sheet',required=True);p.add_argument('--output',required=True);p.add_argument('--revision',required=True);a=p.parse_args();print(json.dumps(build(a.base,a.sheet,a.output,a.revision),indent=2))
