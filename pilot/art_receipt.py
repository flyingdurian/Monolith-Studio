"""Local verified partial-art receipt; never an overall delivery or creative acceptance."""
from art_batch01 import ORIGINAL_SHA,SCENE_SHA,PROJECT,digest
from engine import NOW
def record_batch01(engine,pack):
    if not pack or pack.project!=PROJECT or pack.public['id']!='hq-slice-003-batch01':return False
    root=pack.root
    source=root/'source-delivery.zip'
    if not source.is_file() or digest(source.read_bytes())!=ORIGINAL_SHA or digest((root/'scene.json').read_bytes())!=SCENE_SHA:return False
    with engine.lock,engine.db:
        p=engine.get(PROJECT);t=next((t for t in p['tasks'] if t['id']=='MON-ART-003' and t.get('issue')==4),None)
        if not t:return False
        receipts=t.setdefault('partial_art_receipts',{})
        if ORIGINAL_SHA in receipts:return True
        receipts[ORIGINAL_SHA]=dict(stage='B01 + initial B02',archive_sha256=ORIGINAL_SHA,source_commit='d8b0e190f13c7109cf3e579881d6abf5cda97048',url='https://github.com/'+PROJECT+'/pull/6',validation='exact archive and native scene validated locally',creative_status='review-only')
        if not any(u.endswith('/pull/6') for u in t['refs']):t['refs'].append('https://github.com/'+PROJECT+'/pull/6')
        # Never overwrite a Director-local decision. Suppress the obsolete ready-to-activate baseline only.
        if 'director local record' not in t.get('source','') and t['state'] in ('ready','unknown'):
            t.update(state='unknown',note='Batch 01 verified and installed: environment + five initial fixed masks. Character production and refined layers pending; private agent execution unknown.',source='verified partial local art receipt',at=NOW())
            t.setdefault('dimensions',{}).update(assignment='unknown',validation_outcome='partial',integration='partial',creative_acceptance='pending',readiness='await_delivery')
        engine.event(PROJECT,'partial art receipt','MON-ART-003 B01 + initial B02 verified; entire production assignment remains open; no creative acceptance.')
        engine.save(p);return True
