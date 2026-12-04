"""Director's revision-scoped creative decisions. Historical intake is not activation."""
import hashlib
from engine import NOW
PROJECT='flyingdurian/Monolith-Studio'
EVIDENCE='https://github.com/'+PROJECT+'/issues/4#issuecomment-7424084790'
DECISIONS={
 'a4e3b0329eb0173664639540b5d83ad58c7070c0dbb662e1f680e5a4469f50bd':{'revision':'B05-r1','scene':'hq-slice-003-b05-r1','creative_status':'rejected','evidence':EVIDENCE},
 'e82d4637feba0e715e280e4d6d0e2f2623a6bfd2538c0ddf4a57f874809529ed':{'revision':'B05-r2','scene':'hq-slice-003-b05-r2','creative_status':'rejected','evidence':EVIDENCE},
}
# Also block exact rejected atlas bytes reused under a different name/manifest.
REJECTED_TEXTURES={
 'c8c52eb544302167762fd2dd716d9f300da76d28ef1b4269eb0779ea810ee244',
 '0daca7144e8ffe36e80da1519323678313c1fb2a7d1d0c4e49c03595dfe88cd4',
 'bea13488c43aa14653a3d1e3313780e2722f1e879b6da929850da418ccd0d095',
 'e68f2c2a477a4dc232806effd517cf7e8b7e81ade194bfb3fa6ff36840ff4acf',
 '804d73169dd4d520e74dc154f7f6444dc7a0278caa89ed061f7b5ab30fb4efce',
 'd42015fdc90d3ddd476a65fa3d267ea715dffdcce214b9bfddad69eaa9f2c297',
 '5d00125b9caad239b71299bba3269bb9883dbd7b34ffda3fb46bf555aba15e65',
}
def check_runtime_pack(pack):
    if pack is None:return
    if pack.project!=PROJECT:return
    if pack.public['id'] in {d['scene'] for d in DECISIONS.values()} or any(hashlib.sha256(v).hexdigest() in REJECTED_TEXTURES for v in pack.files.values()):
        raise ValueError('Director rejected B05-r1/r2 animation. This pack is historical only; select environment-only B01/B02 or a replacement pack. '+EVIDENCE)

def apply_art_decisions(engine):
    """Preserve manual records, scope rejection to assets, suppress obsolete initial activation."""
    with engine.lock,engine.db:
        p=engine.get(PROJECT);t=next((x for x in p['tasks'] if x['id']=='MON-ART-003' and x.get('issue')==4),None)
        if not t:return
        prior=t.get('art_dispositions',{})
        changed=prior!=DECISIONS
        t['art_dispositions']={k:dict(v) for k,v in DECISIONS.items()}
        for sha,r in t.get('partial_art_receipts',{}).items():
            if sha in DECISIONS and r.get('creative_status')!='rejected':
                r['creative_status']='rejected';r['creative_evidence']=EVIDENCE;changed=True
        if 'director local record' not in t.get('source','') and t['state'] in ('ready','unknown'):
            note='B05-r1/r2 creatively rejected; replacements in production per Director. B01–B04 not rejected by this decision. Await next art delivery; no private activity telemetry.'
            if t.get('note')!=note or t['state']!='unknown' or t.get('dimensions',{}).get('readiness')!='await_delivery':
                t.update(state='unknown',note=note,source='Director creative disposition / repository record',at=NOW())
                t.setdefault('dimensions',{}).update(assignment='unknown',readiness='await_delivery',creative_acceptance='pending')
                changed=True
        if changed:
            engine.save(p);engine.event(PROJECT,'art creative disposition','B05-r1/r2 rejected; historical receipts retained. MON-ART-003 remains open. '+EVIDENCE)
