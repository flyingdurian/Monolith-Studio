"""Curated Direction C work-order migration; no external writes or activity inference."""
from coordination import make_task,local
from original_checkpoint import MONOLITH,PILOT
from protocol11 import candidate_id
from engine import NOW
REV='direction-c-2026-12-04'
CANDIDATE={'version':'Rainline Yard 02','source_commit':'75d4df5de9b739817a9269bb3ef1f66909ff97b1','packages':[{'identity':'STICKMAN_VANCOUVER_Rainline_02_Windows.zip','sha256':'8510a05785afe739598e069fa7ab4bc89ecaae50292353c4bd6748e7fe92782c'},{'identity':'STICKMAN_VANCOUVER_Rainline_02_QA_INTERNAL.zip','sha256':'4cedd18671a33f5daf372e9df24bf271d053d7190ff17dd5e345f861ecaf5127'}]}
def apply_direction_c(e):
    with e.lock,e.db:
        p=e.get(MONOLITH)
        if p.get('direction_c_revision')!=REV:
            base='https://github.com/'+MONOLITH
            old=next((t for t in p['tasks'] if t.get('issue')==4),None)
            if old and old['id']=='MON-ART-002':
                old['prior_scope']={'id':old['id'],'title':old['title'],'note':old['note'],'refs':old['refs']}
                old.update(id='MON-ART-003',work_order='MON-ART-003',title='Direction C production headquarters vertical slice',refs=[base+'/issues/4'])
                # Preserve a real manual submission or note on the same issue. Reject exploration evidence as a production delivery.
                ob=old.get('observed_delivery',{})
                if ob.get('url')==base+'/pull/5':old['prior_scope']['observation']=old.pop('observed_delivery')
                if not local(old):old.update(state='ready',note='Canonical production issue #4. Direction C selected; confirm specialist not already activated.',source='curated Director decision',at=NOW());old['dimensions']={'assignment':'ready','readiness':'activate'}
                for t in p['tasks']:
                    if t is not old:t['deps']=['MON-ART-003'+d[len('MON-ART-002'):] if d=='MON-ART-002' or d.startswith('MON-ART-002@') else d for d in t['deps']]
            if not any(t['id']=='MON-ART-003' for t in p['tasks']):
                make_task(p,'MON-ART-003','pixel-art',4,'Direction C production headquarters vertical slice','Canonical production; confirm no duplicate activation.',[base+'/issues/4'])
            t=next((t for t in p['tasks'] if t['id']=='MON-ART-002'),None)
            if not t:t=make_task(p,'MON-ART-002','pixel-art',3,'Visual development A/B/C exploration','PR #5 delivered; Direction C selected. Static exploration not production accepted.',[base+'/issues/3',base+'/pull/5'],state='delivered',readiness='no_action')
            if t:
                t['repository_review_completed']=True
                if not local(t):t['dimensions'].update(assignment='completed',readiness='no_action',creative_acceptance='not_applicable')
            for signal in p.get('signals',{}).values():
                if signal.get('task')=='MON-ART-002' and signal.get('url')==base+'/pull/5':signal['acknowledged']=True
            p['build']='Direction C approved as direction only; MON-ART-003 production pending';p['direction_c_revision']=REV;e.save(p);e.event(MONOLITH,'baseline','Exploration #3/PR #5 complete; canonical production #4 MON-ART-003; creative gate closed.')
        p=e.get(PILOT)
        if p.get('direction_c_revision')==REV:return
        base='https://github.com/'+PILOT;cid=candidate_id(CANDIDATE)
        history=p.setdefault('candidate_history',[])
        same=next((c for c in history if c['id']==cid or (c['candidate']['source_commit']==CANDIDATE['source_commit'] and {z['sha256'] for z in c['candidate']['packages']}=={z['sha256'] for z in CANDIDATE['packages']})),None)
        if not same:
            same=dict(id=cid,candidate=CANDIDATE,delivery_confirmed=True,qa_reviewed=False,release_gate='hold',creative_acceptance='rejected',note='Lead delivery report PR #59; Director ratings unchanged and HOLD. Independent QA activated per Director record, outcome pending. Package bytes not retrieved by Monolith. '+base+'/pull/59#issuecomment-7422428137');history.append(same)
        if not any(t.get('candidate_dependency')==same['id'] and t['role']=='qa' for t in p['tasks']):
            p['tasks'].append(dict(id='QA-004-'+same['id'][:10],work_order='QA-004',role='qa',issue=33,title='Independent Rainline Yard 02 review',state='submitted',deps=[],candidate_dependency=same['id'],note='Director reported QA already activated; independent result not yet established. '+base+'/issues/33#issuecomment-7422428939',refs=[base+'/issues/33',base+'/pull/59'],dimensions=dict(assignment='submitted',readiness='no_action'),at=NOW(),source='curated Director submission report'))
        for ident,pr,note in [('ENGINE-010',59,'Exact Rainline Yard 02 delivered; creative HOLD, independent QA pending.'),('ART-006',58,'Specialist delivery and Lead-reported integration; no new art commission for this order.'),('AUDIO-005',57,'Specialist delivery and selected cues integrated per Lead report.'),('GAMEPLAY-002',56,'Specialist delivery and partial evaluator adapter per Lead report.')]:
            t=next((t for t in p['tasks'] if t['id']==ident),None)
            if t and not local(t):
                t.update(state='delivered',note=note,at=NOW(),source='curated GitHub delivery report',refs=list(dict.fromkeys(t['refs']+[base+'/pull/'+str(pr)])));t['dimensions'].update(assignment='delivered',readiness='no_action',integration='partial')
        for ident,role,n,title in [('ENGINE-011','lead',60,'Rainline Yard 03 — visible destruction and interactive 3D combat'),('ART-007','art',61,'Modular vehicle damage and expressive directional combat assets'),('SIM-005','sim',62,'Fair, readable tiered 3D combat decision policies'),('GAMEPLAY-003','gameplay',63,'Combo flow, directional injuries and differentiated toy weapon combat')]:
            make_task(p,ident,role,n,title,'New repository assignment. Confirm activation and dependencies with Lead; no live conversation telemetry.',[base+'/issues/'+str(n)])
        p['historical_issue_floor']=max(p.get('historical_issue_floor',0),63)
        if history[-1]['id']==same['id']:p['build']='Rainline Yard 02 delivered · creative HOLD · QA activated per report; ENGINE-011 corrective work order'
        p['direction_c_revision']=REV;e.save(p);e.event(PILOT,'baseline','Rainline Yard 02 exact delivery and Director-reported QA activation; ENGINE-011 / ART-007 / SIM-005 / GAMEPLAY-003 observed.')
