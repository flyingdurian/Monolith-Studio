"""Immutable, checksum-verified incremental art intake. No code from archives is executed."""
import argparse,hashlib,json,re,stat,tempfile,zipfile,io
from pathlib import Path,PurePosixPath
from scene_pack import ScenePack,png_size
from art_decisions import DECISIONS

MAX_BYTES=160*1024*1024
SHA=re.compile(r'^[0-9a-f]{64}$')
BATCH=re.compile(r'^mon-art-003-b0[1-7]-r[1-9][0-9]*$')
STAGES={'01':'environment','02':'occlusion','03':'character-masters','04':'miniatures','05':'animation','06':'portraits','07':'interactions'}
PROJECT='flyingdurian/Monolith-Studio'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def safe(name):
    require(isinstance(name,str) and len(name)<=200 and all(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*',p) and not p.endswith('.') and p.split('.')[0].lower() not in {'con','prn','aux','nul',*[f'com{i}' for i in range(1,10)],*[f'lpt{i}' for i in range(1,10)]} for p in name.split('/')), 'Unsafe archive path: '+str(name))
    return PurePosixPath(name)
def intake(archive,expected_sha,store):
    archive=Path(archive);store=Path(store);require(SHA.fullmatch(expected_sha) is not None,'Expected archive SHA-256 required')
    require(archive.stat().st_size<=MAX_BYTES,'Archive exceeds limit')
    payload=archive.read_bytes();require(len(payload)<=MAX_BYTES and digest(payload)==expected_sha,'Archive size or SHA-256 mismatch')
    store.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        infos=z.infolist();require(1<=len(infos)<=512,'Archive member count')
        require(sum(i.file_size for i in infos)<=MAX_BYTES,'Uncompressed archive size exceeds limit')
        members={};casefold=set()
        for i in infos:
            if i.is_dir():
                safe(i.filename.rstrip('/'));continue
            safe(i.filename);require(i.filename.casefold() not in casefold,'Duplicate archive path')
            mode=(i.external_attr>>16)&0o170000
            require(mode in (0,stat.S_IFREG),'Nonregular archive member')
            require(not i.flag_bits&1,'Encrypted ZIP unsupported')
            require(i.filename not in ('receipt.json','archive.zip'),'Reserved path')
            casefold.add(i.filename.casefold());members[i.filename]=i
        require('batch.json' in members and members['batch.json'].file_size<=256*1024,'batch.json missing or too large')
        m=json.loads(z.read('batch.json'))
        require(m.get('version')=='1.0' and m.get('project')==PROJECT and m.get('assignment')=='MON-ART-003','Wrong batch contract/project/assignment')
        ident=m.get('id','');require(isinstance(ident,str) and BATCH.fullmatch(ident),'Batch ID format')
        stage=STAGES[ident.split('-')[3][1:]];require(m.get('stage')==stage,'Batch stage mismatch')
        require(m.get('creative_status')=='review-only','Creative acceptance cannot be supplied by intake')
        rows=m.get('files');require(isinstance(rows,list) and 1<=len(rows)<=511,'File manifest required')
        listed={}
        for f in rows:
            path=f.get('path');safe(path)
            require(path not in listed and path!='batch.json' and path in members,'Unknown/duplicate manifest path')
            require(isinstance(f.get('sha256'),str) and SHA.fullmatch(f['sha256']) and type(f.get('bytes')) is int and f['bytes']==members[path].file_size,'Invalid declared file hash/size')
            require(all(isinstance(f.get(k),str) and f[k].strip() for k in ('kind','provenance','license')),'Missing provenance/rights/kind')
            listed[path]=f
        require(set(listed)==set(members)-{'batch.json'},'Undeclared archive member')
        target=store/ident;require(not target.exists(),'Immutable batch already exists; use a new revision')
        with tempfile.TemporaryDirectory(prefix='.intake-',dir=store) as temp:
            root=Path(temp)/ident;root.mkdir()
            for path,i in members.items():
                data=z.read(i)
                if path!='batch.json':require(digest(data)==listed[path]['sha256'],'File SHA-256 mismatch: '+path)
                p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            scene=m.get('scene')
            if scene is not None:
                require(scene=='scene.json' and scene in listed,'scene.json must be declared at root')
            if stage=='environment' and scene is None:
                clean=[f for f in rows if f['kind']=='clean-base']
                require(len(clean)==1,'Environment batch requires exactly one clean-base PNG or declared scene.json')
                f=clean[0];require(f['path'].lower().endswith('.png'),'Clean base must be PNG')
                data=(root/f['path']).read_bytes();w,h=png_size(data)
                pack={'version':'1.1','id':ident,'project':PROJECT,'size':[w,h],
                    'assets':[{'id':'hq-base','path':f['path'],'size':[w,h],'sha256':f['sha256'],'filter':'linear','license':f['license'],'provenance':f['provenance']}],
                    'layers':[{'asset':'hq-base','rect':[0,0,w,h],'z':0}],'actors':[],'hotspots':[],'walkable':[]}
                (root/'scene.json').write_text(json.dumps(pack,indent=2),encoding='utf-8');scene='scene.json'
            validated=ScenePack(root) if scene else None
            if validated:
                require(validated.project==PROJECT,'Runtime scene project mismatch')
                runtime=json.loads((root/'scene.json').read_text(encoding='utf-8'))
                require(all(a['path'] in listed for a in runtime['assets']),'Runtime texture not declared in batch')
            (root/'archive.zip').write_bytes(payload)
            receipt={'assignment':'MON-ART-003','id':ident,'stage':stage,'archive_sha256':expected_sha,'files_verified':len(rows),'runtime_scene_validated':bool(validated),'scene_size':validated.public['size'] if validated else None,'actor_count':len(validated.public['actors']) if validated else None,'creative_status':DECISIONS.get(expected_sha,{}).get('creative_status','review-only'),'browser_review':'not_run','activation':'not automatic'}
            (root/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
            root.rename(target)
        return receipt,target

def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--sha256',required=True);p.add_argument('--store',type=Path,required=True)
    a=p.parse_args();receipt,target=intake(a.archive,a.sha256,a.store);print(json.dumps(receipt,indent=2));print('Verified batch:',target)
if __name__=='__main__':main()
