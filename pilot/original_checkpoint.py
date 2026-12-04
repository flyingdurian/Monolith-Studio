"""Additive M1.2 evidence migration. Preserve local decisions, historical candidate records and chat links."""
import json
from engine import NOW
from protocol11 import candidate_id
PILOT='flyingdurian/stickman-vancouver'; MONOLITH='flyingdurian/Monolith-Studio'; CAPTURED='2026-12-04T18:29:00+00:00'
CANDIDATE={'version':'Rainline Yard 01','source_commit':'4c2fa90cd9dfe149a0554183307b19790b6b1b1c','packages':[{'identity':'STICKMAN_VANCOUVER_Rainline_01_Windows.zip','sha256':'0646e1e9634ba95df62f0523903643f85ee0ceee5bc5723cc54f3311be6b5dca'},{'identity':'STICKMAN_VANCOUVER_Rainline_01_QA_INTERNAL.zip','sha256':'1d7f94d8508b991fd83f5120181f2c6b3fa76ca3b5cde9170882153432f92572'}]}
BASE='https://github.com/'+PILOT; EVIDENCE=BASE+'/issues/49#issuecomment-7420110718'; QA=BASE+'/issues/33#issuecomment-7420111696'; ART=BASE+'/issues/47#issuecomment-7420112520'; CID=candidate_id(CANDIDATE)
def record(key,kind,title,url,body,state='open',sha=None):return dict(key=key,kind=kind,title=title,url=url,body=body,state=state,updated='2026-12-04T18:14:00Z',merged=None,head_sha=sha)
RECORDS=[record('issue:49','issue','[ENGINE-009] Core experience reset',BASE+'/issues/49','Corrective playground work order; preserve history.'),record('pr:51','pr','[ENGINE-009] deliver Rainline Yard authored-motion playground experiment',BASE+'/pull/51','Draft delivery; 21/21 reported graphical controls, CI success. Windows export not launch; independent QA pending; creative HOLD.',sha='681350c107b176eb9c2adc3b0c01c895a2279ce9'),record('ci:47394419853','ci','ENGINE-009 GitHub Actions',BASE+'/actions/runs/47394419853','Observed workflow conclusion; does not establish release acceptance.','success',CANDIDATE['source_commit']),record('comment:7420110718','comment','Lead exact candidate delivery',EVIDENCE,'Lead reported package hashes; bytes not independently retrieved by Monolith.'),record('comment:7420111696','comment','Lead requested independent QA',QA,'Exact Rainline Yard 01 independent review requested, including post-crash exit regression.'),record('comment:7420112520','comment','Lead ART-005 runtime integration report',ART,'Seven clip IDs exercised; full recovery and gear clipping remain open. No new art assignment.')]
def apply_m12(e):
    with e.lock,e.db:
        p=e.get(PILOT)
        if p.get('original_checkpoint')=='m1.2-rainline':return
        history=p.setdefault('candidate_history',[])
        same=next((c for c in history if c['id']==CID or (c['candidate']['source_commit']==CANDIDATE['source_commit'] and {z['sha256'] for z in c['candidate']['packages']}=={z['sha256'] for z in CANDIDATE['packages']})),None)
        if not same:
            same=dict(id=CID,candidate=CANDIDATE,delivery_confirmed=True,qa_reviewed=False,release_gate='hold',creative_acceptance='pending',note='Lead exact delivery and independent review request recorded on GitHub; package bytes not independently verified by Monolith. '+EVIDENCE);history.append(same)
        source='curated GitHub delivery report / interpretation'
        def add(t):
            if not any(x['id']==t['id'] for x in p['tasks']):p['tasks'].append(dict(**t,at=CAPTURED,source=source))
        add(dict(id='ENGINE-009',role='lead',issue=49,title='Rainline Yard experiment',state='delivered',deps=[],note='Exact candidate delivered in draft PR #51; CI success and 21/21 reported controls. Independent review requested. Windows launch and creative acceptance not established.',refs=[BASE+'/pull/51',EVIDENCE],dimensions=dict(assignment='delivered',validation_outcome='partial',integration='partial',release_gate='hold',creative_acceptance='pending',readiness='await_review')))
        art=next((t for t in p['tasks'] if t['id']=='ART-005'),None)
        if art and 'director local record' not in art.get('source',''):
            art.update(note='Lead reported seven clip IDs used in ENGINE-009 normal controls; full recovery and gear clipping open. No new asset assignment.',refs=list(dict.fromkeys(art['refs']+[ART])),at=CAPTURED,source=source)
            art.setdefault('dimensions',{}).update(integration='partial',readiness='no_action')
        if not same.get('qa_reviewed') and not any(t.get('candidate_dependency')==same['id'] and t['role']=='qa' for t in p['tasks']):
            add(dict(id='QA-004-'+same['id'][:10],work_order='QA-004',role='qa',issue=33,title='Independent Rainline Yard 01 review',state='ready',deps=[],candidate_dependency=same['id'],note='Lead requested review of this exact candidate. Confirm QA has not already been activated before sending. Reproduce post-crash exit regression; evaluate controls, authored motion and limitations. '+QA,refs=[QA,BASE+'/pull/51'],dimensions=dict(assignment='ready',readiness='activate')))
        for r in RECORDS:e.db.execute('INSERT OR IGNORE INTO records VALUES(?,?,?)',(PILOT,r['key'],json.dumps(r,sort_keys=True)))
        p['original_checkpoint']='m1.2-rainline'
        if history[-1]['id']==same['id']:p['build']='Rainline Yard 01 delivered · independent QA requested · creative HOLD (GitHub report)'
        e.save(p);e.event(PILOT,'baseline','Rainline Yard exact delivery observed; independent QA ready if not already submitted. Existing decisions retained.')
def seed_monolith(e):
    e.seed(dict(repo=MONOLITH,name='MONOLITH STUDIO',roles={'lead':'Lead Developer','pixel-art':'Pixel Art Director','director':'Project Director'},captured=CAPTURED,source='GitHub MON-ART-001 issue #1; no PR observed; activation unconfirmed.',tasks=[dict(id='MON-ART-001',role='pixel-art',issue=1,title='First original Director sprite and props',state='ready',deps=[],note='Specialist work order exists. No delivery observed. Confirm conversation has not already been activated.',refs=['https://github.com/'+MONOLITH+'/issues/1'],dimensions=dict(assignment='ready',readiness='activate'))],build='M1.2 original identity checkpoint',rules='Original artwork only; see pilot/ART-PIPELINE.md and pilot/ORIGINAL-ART.md. No self-merge or creative acceptance.',records=[]))
