"""Rebuild exact CHARACTER-01 review from pinned prior package and original sprite."""
import argparse,hashlib,json,re,shutil,tempfile,zipfile
from pathlib import Path,PurePosixPath
from review_bundle import RUNTIME,write_deterministic_zip
from run_room_interaction_review import verify_interaction
from run_character01_review import verify_character,BASE_REVIEW,ORIGINAL,IDENTITY
from tools.prepare_character01 import prepare
from studio_directory import RoomCatalog
ROOT=Path(__file__).resolve().parent
PREFIX='Monolith-Room-Interaction-Review/'
def sha(b):return hashlib.sha256(b).hexdigest()
def build(base,source,output,revision):
    base,source,output=map(Path,(base,source,output))
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('Exact source revision required')
    if output.exists() or sha(base.read_bytes())!=BASE_REVIEW or sha(source.read_bytes())!=ORIGINAL:raise ValueError('Exact prior review and original sprite required; fresh output')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp,zipfile.ZipFile(base) as z:
        if z.testzip() is not None:raise ValueError('Base ZIP CRC')
        m=json.loads(z.read(PREFIX+'bundle.json'));names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!={PREFIX+x for x in m['files']}|{PREFIX+'bundle.json'}:raise ValueError('Base member ledger mismatch')
        root=Path(tmp)/'Monolith-Character01-Review';root.mkdir()
        for name,row in m['files'].items():
            rel=PurePosixPath(name);raw=z.read(PREFIX+name)
            if rel.is_absolute() or '..' in rel.parts or '\\' in name or len(raw)!=row['bytes'] or sha(raw)!=row['sha256']:raise ValueError('Invalid base member '+name)
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        (root/'bundle.json').write_bytes(z.read(PREFIX+'bundle.json'));verify_interaction(root)
        for name in RUNTIME:shutil.copyfile(ROOT/name,root/'pilot'/name)
        shutil.copyfile(ROOT/'run_character01_review.py',root/'run_character01_review.py');shutil.copyfile(ROOT/'tools/prepare_character01.py',root/'art-source/prepare_character01.py');prepare(root,source)
        RoomCatalog(root/'catalog/rooms.json').program(json.loads((ROOT/'seed.json').read_text()))
        (root/'Launch-Windows.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_character01_review.py\r\ngoto end\r\n:fallback\r\npython run_character01_review.py\r\n:end\r\nif errorlevel 1 pause\r\n')
        (root/'README.txt').write_text('MONOLITH STUDIO — CHARACTER-01 DETAIL REVIEW (OFFLINE)\n\nOriginal Monolith HQ and both approved cutaways preserved. Select Stickman Vancouver, Lead Developer office, then Preview seated character (art only). Restore empty office returns exact prior artwork. The actual Art Director sprite is retained unchanged in art-source; native derivative, provisional contact shadow and chair foreground are separate layers. No standing or matching overhead art yet. No inferred presence, typing, animation, work mutation or creative acceptance. Fourteen detailed locations remain pending. Native independent composition proof in art-source is not a browser screenshot.\n\nWindows Launch-Windows.cmd; macOS/Linux python3 run_character01_review.py. Verify-only does not create local data. Developer team owns technical review; no Director setup, spending or testing required.\n',encoding='utf-8')
        m.pop('interaction_review');m.update(source_revision=revision,character01_review=IDENTITY,files={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(root.rglob('*')) if p.is_file() and p.name!='bundle.json'})
        (root/'bundle.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8');verify_character(root)
        staged=Path(tmp)/'review.zip';write_deterministic_zip(root,staged)
        with zipfile.ZipFile(staged) as out:
            if out.testzip() is not None:raise ValueError('Output CRC failure')
        staged.replace(output)
    return dict(bytes=output.stat().st_size,sha256=sha(output.read_bytes()),members=len(m['files'])+1,revision=revision)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True);p.add_argument('--source',required=True);p.add_argument('--output',required=True);p.add_argument('--revision',required=True);a=p.parse_args();print(json.dumps(build(a.base,a.source,a.output,a.revision),indent=2))
