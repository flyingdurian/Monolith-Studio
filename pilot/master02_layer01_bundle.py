"""Build deterministic private MASTER-LAYER-01 from exact prior review and art."""
import argparse,hashlib,io,json,re
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from master02_layer01 import DELIVERY_SHA,MANIFEST_SHA
BASE='6082784d14b8ba0d3d02cec060e8280edd6c229e91ad31514473401950be325e'
PROJECT='flyingdurian/stickman-vancouver'
PREFIX='Monolith-Master02-Reference/'
OUTPUT='Monolith-Master-Layer01-Review/'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def ledger(raw):return dict(bytes=len(raw),sha256=sha(raw))
def read_zip(raw,prefix):
    with ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'ZIP CRC')
        out={}
        for info in z.infolist():
            name=info.filename;p=PurePosixPath(name)
            need(not info.is_dir() and name.startswith(prefix) and not p.is_absolute() and '..' not in p.parts and '\\' not in name,'unsafe ZIP member')
            k=name[len(prefix):];need(k and k not in out,'duplicate ZIP member');out[k]=z.read(info)
        return out
def build(base_path,source_path,revision,delivery_path,output):
    need(re.fullmatch('[0-9a-f]{40}',revision) is not None,'exact source revision')
    base=Path(base_path).read_bytes();need(sha(base)==BASE,'prior release pin')
    files=read_zip(base,PREFIX);m=json.loads(files.pop('bundle.json'))
    need(set(files)==set(m['files']) and all(ledger(v)==m['files'][k] for k,v in files.items()),'prior file ledger')
    source=Path(source_path).read_bytes();new=read_zip(source,'pilot/')
    need({'launch.py','index.html','master02_layer01.py','run_master02_layer01_review.py','master02_layer01_bundle.py'}<=set(new),'complete exact source package')
    files={k:v for k,v in files.items() if not k.startswith('pilot/')}
    files.update({'pilot/'+k:v for k,v in new.items()})
    art=Path(delivery_path).read_bytes();need(sha(art)==DELIVERY_SHA,'delivery archive pin')
    a=read_zip(art,'');need(len(a)==18 and all('/' not in k for k in a),'exact flat art archive')
    lines=[line.split(maxsplit=1) for line in a['SHA256SUMS'].decode().splitlines()]
    need(len(lines)==17 and {n.strip() for _,n in lines}==set(a)-{'SHA256SUMS'} and all(sha(a[n.strip()])==h for h,n in lines),'art ledger')
    need(sha(a['manifest.json'])==MANIFEST_SHA,'art manifest pin')
    runtime={'manifest.json','clean.png','glass.png','foreground.png','chair.png','screen-1.png','screen-2.png','empty.png','chair-only.png'}
    files.update({'art-source/master-layer-01/'+k:a[k] for k in runtime})
    files['art-source/ART-MASTER-LAYER-01.zip']=art
    files['run_master02_layer01_review.py']=new['run_master02_layer01_review.py']
    files['Launch-Windows.cmd']=b'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 goto fallback\r\npy -3 run_master02_layer01_review.py\r\ngoto end\r\n:fallback\r\npython run_master02_layer01_review.py\r\n:end\r\nif errorlevel 1 pause\r\n'
    files['README.txt']=('MASTER-LAYER-01 — private offline art comparison\n\nOpen Launch-Windows.cmd or run python3 run_master02_layer01_review.py. Python 3.10+; no extra packages. Close other Monolith instances first. The approved original is the default. In the management view use Layered empty bay or Chair and neutral screens (art only) to view the independently validated lower-left crop; the native canvas independently assembles the supplied layers. This is a preliminary chair/monitor review, not production furniture or agent presence. All prior art remains unchanged; no actual character or motion in the new master. Recorded project information remains separate and cached. --verify-only checks integrity.\n').encode()
    m['source_revision']=revision;m['master02_layer01']=dict(kind='lower-1-art-comparison',base_review_sha256=BASE,delivery_sha256=DELIVERY_SHA,manifest_sha256=MANIFEST_SHA,project=PROJECT,creative_acceptance=False,production_navigation=False)
    m['master02_layer01_source_package_sha256']=sha(source)
    m['files']={k:ledger(v) for k,v in sorted(files.items())};files['bundle.json']=(json.dumps(m,sort_keys=True,indent=2)+'\n').encode()
    output=Path(output);need(not output.exists(),'output exists')
    with ZipFile(output,'x',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(files.items()):
            info=ZipInfo(OUTPUT+name,(1980,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    print(sha(output.read_bytes()),output.stat().st_size,len(files),sha(files['bundle.json']))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--source-zip',type=Path,required=True);p.add_argument('--source-revision',required=True);p.add_argument('--delivery',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    build(a.base,a.source_zip,a.source_revision,a.delivery,a.output)
