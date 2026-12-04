"""Bridge the independently delivered legacy Batch 01 into standard immutable art intake.
Only the pinned original delivery is accepted. Do not execute source build.py.
"""
import argparse,json,re,stat,tempfile,zipfile
from pathlib import Path
from art_intake import intake,digest,safe,require,PROJECT,MAX_BYTES
ORIGINAL_SHA='a1b779f4797562514a9d93ecabed7f8c7ba4eb367e1cfe12c0fcef0f60f286e7'
SCENE_SHA='bccceba76edca2672b3dfd32450451177684a9b557499c63661d58950ff7d249'
SOURCE_SHA='0fbd948c1c76f6c79046631d975b7ae93183d2631ae6c887d689195346558238'

def import_batch01(archive,store):
    archive=Path(archive);require(archive.stat().st_size<=MAX_BYTES,'Archive exceeds limit')
    payload=archive.read_bytes();require(digest(payload)==ORIGINAL_SHA,'Original specialist archive hash mismatch')
    with zipfile.ZipFile(archive) as z:
        infos=z.infolist();require(len(infos)<=512 and sum(i.file_size for i in infos)<=MAX_BYTES,'Archive bounds')
        files={};seen=set()
        for i in infos:
            name=i.filename.rstrip('/');safe(name);require(name.casefold() not in seen,'Duplicate archive path');seen.add(name.casefold())
            if i.is_dir():continue
            require((i.external_attr>>16)&0o170000 in (0,stat.S_IFREG) and not i.flag_bits&1,'Unsupported ZIP member')
            files[name]=z.read(i)
    ledger={}
    for line in files['SHA256SUMS'].decode().splitlines():
        sha,name=line.split(None,1);name=name.removeprefix('./');safe(name)
        require(re.fullmatch('[0-9a-f]{64}',sha) is not None and name not in ledger,'Invalid ledger');ledger[name]=sha
    require(set(ledger)==set(files)-{'SHA256SUMS'},'Missing or extra ledger members')
    require(all(digest(files[n])==h for n,h in ledger.items()),'Specialist member hash mismatch')
    require(digest(files['scene.json'])==SCENE_SHA and digest(files['source/hq-original-full-resolution.png'])==SOURCE_SHA,'Pinned scene/source mismatch')
    require(not {'source-delivery.zip','batch.json'}&files.keys(),'Reserved normalization member')
    files['source-delivery.zip']=payload
    manifest=dict(version='1.0',project=PROJECT,assignment='MON-ART-003',id='mon-art-003-b01-r1',stage='environment',creative_status='review-only',scene='scene.json',source_delivery={'version':'0.1.0','sha256':ORIGINAL_SHA,'coverage':['B01','B02-initial'],'pr':6,'commit':'d8b0e190f13c7109cf3e579881d6abf5cda97048'},files=[])
    for name,data in sorted(files.items()):
        kind='clean-base' if name=='source/hq-original-full-resolution.png' else 'runtime-layer' if name.startswith('exports/') else 'source-or-review'
        manifest['files'].append(dict(path=name,kind=kind,bytes=len(data),sha256=digest(data),license='project-review; see original LICENSE.md',provenance='MON-ART-003 PR #6 specialist v0.1.0; see original PROVENANCE.md'))
    with tempfile.TemporaryDirectory() as tmp:
        norm=Path(tmp)/'normalized.zip'
        with zipfile.ZipFile(norm,'w',zipfile.ZIP_DEFLATED) as z:
            for name,data in sorted(files.items()):z.writestr(name,data)
            z.writestr('batch.json',json.dumps(manifest,indent=2))
        receipt,target=intake(norm,digest(norm.read_bytes()),store)
    return {**receipt,'source_archive_sha256':ORIGINAL_SHA,'source_manifest_sha256':SCENE_SHA,'source_ledger_files_verified':len(ledger),'coverage':['B01','B02-initial']},target
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--store',required=True);a=p.parse_args();r,t=import_batch01(a.archive,a.store);print(json.dumps(r,indent=2));print(t)
