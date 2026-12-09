"""Build a deterministic private source-only Master 02 review from exact inputs."""
import argparse,hashlib,io,json,re
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
BASE='c63bdee86f6a39af9642ed3393701716506bf447db204d04fdeb6b77234a908b'
SOURCE='a7ea4ab8987891bbf2a4b3b50f0b22284de558831d83a8296b7c100b2c2775a2'
RGB='e9f52b43a6db00a8ccb98c67b9371b802f6fbc32986ea49de32df89396cefd19'
PREFIX='Monolith-Character01-Review/'
OUTPUT='Monolith-Master02-Reference/'
NAME='art-source/ART-MASTER-BASE-02-approved-visual-master.png'
PROJECT='flyingdurian/stickman-vancouver'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def ledger(b):return dict(bytes=len(b),sha256=sha(b))

def read_zip(raw,prefix):
    with ZipFile(io.BytesIO(raw)) as z:
        require(z.testzip() is None,'ZIP CRC')
        out={}
        for i in z.infolist():
            name=i.filename;p=PurePosixPath(name)
            require(not i.is_dir() and name.startswith(prefix) and not p.is_absolute() and '..' not in p.parts and '\\' not in name,'unsafe ZIP member')
            key=name[len(prefix):];require(key and key not in out,'duplicate ZIP member')
            out[key]=z.read(i)
        return out

def build(base_path,source_zip,revision,approved_path,output):
    require(re.fullmatch('[0-9a-f]{40}',revision) is not None,'exact source revision')
    base=Path(base_path).read_bytes();require(sha(base)==BASE,'prior CHARACTER-01 archive pin')
    files=read_zip(base,PREFIX);manifest=json.loads(files.pop('bundle.json'))
    require(set(files)==set(manifest['files']) and all(ledger(v)==manifest['files'][k] for k,v in files.items()),'prior release ledger')
    source=Path(source_zip).read_bytes();new=read_zip(source,'pilot/')
    require({'launch.py','index.html','master02.py','studio_directory.py','studio_overview.js','run_master02_review.py','master02_review_bundle.py'}<=set(new),'exact CI source package required')
    # Preserve all old art; replace only the actual pilot source package.
    files={k:v for k,v in files.items() if not k.startswith('pilot/')}
    files.update({'pilot/'+k:v for k,v in new.items()})
    approved=Path(approved_path).read_bytes();require(sha(approved)==SOURCE and len(approved)==2612694,'approved source pin')
    files[NAME]=approved;files['run_master02_review.py']=new['run_master02_review.py']
    files['Launch-Windows.cmd']=b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_master02_review.py\r\ngoto end\r\n:fallback\r\npython run_master02_review.py\r\n:end\r\nif errorlevel 1 pause\r\n'
    files['README.txt']=('MASTER-REFERENCE-02 — private offline review\n\nOpen Launch-Windows.cmd, or run python3 run_master02_review.py. Python 3.10+; no additional Python packages needed for this source-only reference. Close other Monolith review instances before starting. The browser opens Stickman Vancouver management view with the exact approved rainy-night source. Switch to illustrated inspection for the earlier cutaways, or select Monolith for the original HQ. Work records are cached, not live. Source-only reference: no production layers, occupants, motion or monitor activity. Previous CHARACTER-01 art retained. --verify-only checks integrity without launching.\n').encode()
    manifest['source_revision']=revision
    manifest['master02_reference']=dict(kind='approved-source-only',project=PROJECT,base_review_sha256=BASE,source_sha256=SOURCE,decoded_rgb_sha256=RGB,source_package_sha256=sha(source),layered_slice=False)
    manifest['files']={k:ledger(v) for k,v in sorted(files.items())}
    files['bundle.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    output=Path(output);require(not output.exists(),'output already exists')
    with ZipFile(output,'x',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            entry=ZipInfo(OUTPUT+name,(1980,1,1,0,0,0));entry.compress_type=ZIP_DEFLATED;entry.external_attr=0o100644<<16
            z.writestr(entry,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    print(sha(output.read_bytes()),output.stat().st_size,len(files),sha(files['bundle.json']))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True,type=Path);p.add_argument('--source-zip',required=True,type=Path);p.add_argument('--source-revision',required=True);p.add_argument('--approved',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    build(a.base,a.source_zip,a.source_revision,a.approved,a.output)
