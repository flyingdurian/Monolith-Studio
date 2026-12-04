"""Pinned, verified partial-art receipts; never overall delivery or creative acceptance."""
from art_batch01 import ORIGINAL_SHA,SCENE_SHA,PROJECT,digest
from engine import NOW
from art_decisions import DECISIONS

B05_SHA='a4e3b0329eb0173664639540b5d83ad58c7070c0dbb662e1f680e5a4469f50bd'
B05_SCENE_SHA='030acb941d73405b3b693fb6b0062e7d91b07bbef3bcd6c24940b901dfcd755a'
PACKS={
    'hq-slice-003-batch01':('source-delivery.zip',ORIGINAL_SHA,SCENE_SHA,'B01 + initial B02','d8b0e190f13c7109cf3e579881d6abf5cda97048','Environment + five initial fixed masks. Character production and refined layers pending.'),
    'hq-slice-003-b05-r1':('archive.zip',B05_SHA,B05_SCENE_SHA,'B01–B05 r1 (partial idle proof)','4a5ee1a1de066df372364a45f4b60f953ae662d8','Environment and three fixed-position idle proofs. Walk, work, delivery, portraits, refined occlusion and navigation pending.'),
}

def record_art_pack(engine,pack):
    if not pack or pack.project!=PROJECT:return False
    spec=PACKS.get(pack.public['id'])
    if not spec:return False
    filename,sha,scene_sha,stage,commit,note=spec
    root=pack.root;source=root/filename
    if not source.is_file() or digest(source.read_bytes())!=sha or digest((root/'scene.json').read_bytes())!=scene_sha:return False
    with engine.lock,engine.db:
        p=engine.get(PROJECT);t=next((t for t in p['tasks'] if t['id']=='MON-ART-003' and t.get('issue')==4),None)
        if not t:return False
        receipts=t.setdefault('partial_art_receipts',{})
        if sha in receipts:return True
        receipts[sha]=dict(stage=stage,archive_sha256=sha,source_commit=commit,url='https://github.com/'+PROJECT+'/pull/6',validation='exact archive and native scene validated locally',creative_status=DECISIONS.get(sha,{}).get('creative_status','review-only'))
        if not any(u.endswith('/pull/6') for u in t['refs']):t['refs'].append('https://github.com/'+PROJECT+'/pull/6')
        # Preserve manually recorded decisions and do not replace a newer receipt with an older scope.
        if 'director local record' not in t.get('source','') and t['state'] in ('ready','unknown') and not t.get('art_dispositions') and sha not in DECISIONS and (sha==B05_SHA or B05_SHA not in receipts):
            t.update(state='unknown',note=stage+' verified and installed: '+note+' Private agent execution unknown.',source='verified partial local art receipt',at=NOW())
            t.setdefault('dimensions',{}).update(assignment='unknown',validation_outcome='partial',integration='partial',creative_acceptance='pending',readiness='await_delivery')
        engine.event(PROJECT,'partial art receipt','MON-ART-003 '+stage+' verified; entire production assignment remains open; no creative acceptance.')
        engine.save(p);return True

# Existing launcher API retained for compatibility.
record_batch01=record_art_pack
