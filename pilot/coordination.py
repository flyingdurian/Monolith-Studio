"""Additive workflow observations and briefing. Never infer private chat execution."""
import json,re,datetime,hashlib
from checkpoint import Studio
from engine import NOW,parse_report
from protocol11 import candidate_id
from original_checkpoint import PILOT,MONOLITH,CID

PREFIXES={PILOT:{'ENGINE':'lead','ART':'art','AUDIO':'audio','SIM':'sim','QA':'qa','WORLD':'world','GAMEPLAY':'gameplay'},MONOLITH:{'MON-ART':'pixel-art','MON-ENGINE':'lead'}}
ORDER=re.compile(r'^\[([A-Z][A-Z0-9-]{1,48}-[0-9]{3,})\]\s*(.+)$')
BASE='https://github.com/'+PILOT
MBASE='https://github.com/'+MONOLITH
QA_REF=BASE+'/issues/33#issuecomment-7420598875'
DIRECTOR_REF=BASE+'/issues/33#issuecomment-7421380619'
REV='2026-12-04-reset-1'

def title_order(title):
    m=ORDER.match(title or '')
    return (m.group(1),m.group(2)) if m else (None,None)

def make_task(p,ident,role,issue,title,note,refs,state='ready',readiness='activate'):
    if any(x['id']==ident or x.get('issue')==issue for x in p['tasks']):return None
    if role not in p['roles']:return None
    t=dict(id=ident,role=role,issue=issue,title=title,note=note,refs=refs,state=state,deps=[],at=NOW(),source='curated GitHub evidence / interpretation',dimensions=dict(assignment=state,readiness=readiness))
    p['tasks'].append(t);return t

def local(t):return 'director local record' in t.get('source','')

def apply_reset(e):
    """Curated one-time migration from independently retrieved GitHub evidence; no private package retrieval."""
    with e.lock,e.db:
        p=e.get(PILOT)
        if p.get('reset_revision')!=REV:
            p.setdefault('work_order_prefixes',PREFIXES[PILOT]);p.setdefault('signals',{});p.setdefault('historical_issue_floor',55)
            # Reconcile the exact historical candidate, not whichever is newest.
            c=next((x for x in p.get('candidate_history',[]) if x['id']==CID),None)
            if c:
                c['repository_review']={'completed':True,'validation_outcome':'fail','release_gate':'hold','report_commit':'54fa345e8303eb169873a4076a5fc1cd2e232cae','url':QA_REF,'creative_feedback_url':DIRECTOR_REF,'creative_acceptance':'pending'}
                if not c.get('qa_reviewed'):
                    c['qa_reviewed']=True;c['release_gate']='hold'
                    c['note']='Independent QA review reported completed; P0 post-crash exit persists, parked occupancy displacement. Director directional feedback is not acceptance. '+QA_REF
                for t in p['tasks']:
                    if t.get('candidate_dependency')==CID:
                        # Keep manual notes/decisions intact; repository review separately prevents duplicate activation.
                        if not local(t):
                            t.update(state='delivered',note='Exact Rainline Yard 01 independent QA completed. P0 exit damage and parked re-entry displacement reproduced; HOLD. '+QA_REF,at=NOW(),source='curated independent QA repository report')
                            t.setdefault('dimensions',{}).update(assignment='completed',validation_outcome='fail',integration='not_applicable',release_gate='hold',creative_acceptance='not_applicable',readiness='no_action')
                        t['repository_review_completed']=True
            for ident,role,n,title,note in [
                ('ENGINE-010','lead',52,'Rainline Yard 02 — expressive damage and convincing physical impacts','New corrective work order; investigate post-crash exit and parked occupancy, retain authored combat. Integrate targeted specialist deliveries when available.'),
                ('ART-006','art',53,'Expressive localized damage, kick and grounded-contact motion','New bounded art assignment; exact ART-001 / ART-005A rig, coordinate region keys through #52.'),
                ('AUDIO-005','audio',54,'Weighty collision and expressive combat impact palette','New bounded audio assignment; differentiated crash, cascade and combat feedback.'),
                ('GAMEPLAY-002','gameplay',55,'Localized damage, resistance and readable critical outcomes','New bounded rules/evaluator assignment; coordinate body-region and feedback keys through #52.')]:
                make_task(p,ident,role,n,title,note+' Confirm actual conversation has not already started; no private execution telemetry.',[BASE+'/issues/'+str(n)])
            for t in p['tasks']:
                if t['id'] in ('ENGINE-008','ENGINE-009','ART-005') and not local(t):t.setdefault('dimensions',{})['readiness']='no_action'
            if c and p['candidate_history'][-1]['id']==CID:p['build']='Rainline Yard 01 independently reviewed · HOLD; ENGINE-010 corrective work order (no new package established)'
            p['reset_revision']=REV;e.save(p);e.event(PILOT,'baseline','ENGINE-010 and ART-006/AUDIO-005/GAMEPLAY-002 observed. Rainline Yard 01 exact QA completed; HOLD. No inferred chat activity.')
        p=e.get(MONOLITH)
        if p.get('reset_revision')!=REV:
            p.setdefault('work_order_prefixes',PREFIXES[MONOLITH]);p.setdefault('signals',{});p.setdefault('historical_issue_floor',4)
            t=next((x for x in p['tasks'] if x['id']=='MON-ART-001'),None)
            if t and not local(t):
                t.update(state='delivered',note='PR #2 delivered; compatibility fixture only. New art direction supersedes original small-format brief.',refs=[MBASE+'/issues/1',MBASE+'/pull/2'],at=NOW(),source='curated GitHub delivery / lead technical review')
                t.setdefault('dimensions',{}).update(assignment='delivered',integration='not_integrated',readiness='no_action')
            make_task(p,'MON-ART-002','pixel-art',4,'High-detail anime/chibi headquarters vertical slice','New art production scope. Read ADR-002 and scene manifest contract; no creative playtest until integrated evidence is ready.',[MBASE+'/issues/4'])
            p['build']='M1.2 engineering preserved · creative rejected · art production reset';p['reset_revision']=REV;e.save(p);e.event(MONOLITH,'baseline','MON-ART-001 delivered; MON-ART-002 bounded vertical slice commissioned. No creative acceptance.')

class CoordinationStudio(Studio):
    @staticmethod
    def eligible(p,t):
        if t.get('observed_delivery') or t.get('observed_blocker') or t.get('repository_review_completed'):return False
        return Studio.eligible(p,t)
    def sync(self,repo,fetch):
        super().sync(repo,fetch)
        self.reconcile(repo)
    def reconcile(self,repo):
        with self.lock,self.db:
            p=self.get(repo);prefixes=p.get('work_order_prefixes',{});signals=p.setdefault('signals',{})
            rows=[json.loads(r[0]) for r in self.db.execute('SELECT data FROM records WHERE repo=?',(repo,))]
            def add_signal(key,kind,role,t,r,detail):
                if key not in signals:
                    signals[key]=dict(id=key,kind=kind,role=role,task=t['id'],url=r['url'],detail=detail,at=NOW(),acknowledged=False)
                    self.event(repo,'actionable observation',detail)
            # Identify work-order proposals via explicit, project-scoped prefix mappings, not GitHub author identity.
            for r in rows:
                ident,title=title_order(r.get('title'))
                if r['kind']!='issue' or r.get('state')!='open' or not ident:continue
                role=prefixes.get(ident.rsplit('-',1)[0]);n=int(r['key'].split(':')[1]);
                if n<=p.get('historical_issue_floor',0):continue
                if role and not any(t['id']==ident or t.get('issue')==n for t in p['tasks']):
                    t=make_task(p,ident,role,n,title,'Observed new GitHub work order. Verify scope/dependencies and activation before recording readiness.',[r['url']],state='unknown',readiness='unknown')
                    if t:
                        t['source']='GitHub issue observed / mapped proposal';add_signal('issue:'+str(n),'new_order',role,t,r,ident+' new work order observed; reconcile readiness')
            # Associate delivery PRs by exact task ID, and report claims by explicit identity and exact candidate.
            for t in p['tasks']:
                ident=t.get('work_order',t['id']);role=t['role'];
                # Avoid automatic association of generic QA PRs with candidate-specific review instances.
                if not t.get('candidate_dependency') and role!='qa':
                    for r in rows:
                        o,title=title_order(r.get('title'))
                        if r['kind']!='pr' or o!=ident or not re.match(r'deliver\b',title or '',re.I) or (r.get('state')!='open' and not r.get('merged')):continue
                        if not r.get('head_sha'):continue
                        key=r['key']+':'+r['head_sha'];
                        if key in t.get('dismissed_observations',[]):continue
                        t['observed_delivery']=dict(id=key,url=r['url'],sha=r['head_sha'],draft=r.get('draft'),merged=r.get('merged'))
                        # For previously reconciled deliveries, don't re-notify unless a distinct observed revision is known.
                        known=any(u==r['url'] for u in t.get('refs',[])) and t.get('dimensions',{}).get('readiness')=='no_action'
                        if not known and role not in ('lead','director') and 'lead' in p['roles']:
                            add_signal(key,'lead_review','lead',t,r,ident+' delivery PR observed; Lead review / integration decision required (not validated)')
                for r in sorted(rows,key=lambda r:(str(r.get('updated') or ''),r['key']),reverse=True):
                    if r['kind']!='comment':continue
                    report=r.get('report')
                    if not report and r.get('issue_number')==t.get('issue'):report=parse_report(r.get('body'),repo,t.get('issue'))
                    if not report or report['department']!=role or report['work_order']!=ident or report['issue']!=t.get('issue'):continue
                    if t.get('candidate_dependency') and (not report.get('candidate') or candidate_id(report['candidate'])!=t['candidate_dependency']):continue
                    if role=='qa' and not t.get('candidate_dependency') and p.get('candidate_history'):continue
                    status=report.get('assignment',report.get('status'))
                    # A report is a claim, not an authoritative promotion. Only latest report per assignment affects safety gate.
                    stamp=str(r.get('updated') or '')+' '+r['key'];previous=t.get('latest_report',{}).get('stamp','')
                    if stamp<previous:break
                    t['latest_report']=dict(stamp=stamp,url=r['url'],status=status)
                    if status=='blocked':t['observed_blocker']=dict(url=r['url'],blockers=report['blockers'],id=r['key']+':'+hashlib.sha256(json.dumps(report,sort_keys=True).encode()).hexdigest()[:16])
                    elif previous<stamp:t.pop('observed_blocker',None)
                    digest=hashlib.sha256(json.dumps(report,sort_keys=True).encode()).hexdigest()[:16];key=r['key']+':'+digest
                    if key in t.get('dismissed_observations',[]):
                        if t.get('observed_blocker',{}).get('id')==key:t.pop('observed_blocker',None)
                        break
                    if status=='blocked' and 'lead' in p['roles']:add_signal(key,'reported_blocker','lead',t,r,ident+' blocker reported: '+'; '.join(report['blockers'])[:350])
                    elif status in ('delivered','completed') and role not in ('lead','director') and 'lead' in p['roles']:
                        t['observed_delivery']=dict(id=key,url=r['url'],report=True);add_signal(key,'lead_review','lead',t,r,ident+' delivery report received; reconcile evidence before integration')
                    if report['approval_required'] and (report.get('readiness')=='await_decision' or status=='approval') and 'director' in p['roles']:
                        add_signal(key+':approval','approval_request','director',t,r,ident+' explicit approval request; inspect scope and evidence')
                    break
            self.save(p)
    def view(self,repo):
        p=super().view(repo);p['briefing']=[]
        for t in p['tasks']:
            if t['eligible']:
                p['briefing'].append(dict(id='task:'+t['id'],kind='activate',role=t['role'],task=t['id'],detail=t['id']+' ready for manual activation — confirm conversation not already active',url=t['refs'][0] if t['refs'] else None))
            elif t.get('dimensions',{}).get('readiness')=='await_decision' or t['state']=='approval':
                p['briefing'].append(dict(id='task:'+t['id'],kind='approval_request',role='director',task=t['id'],detail=t['id']+' recorded decision required',url=t['refs'][0] if t['refs'] else None))
            elif t['state']=='blocked' or t.get('observed_blocker'):
                p['briefing'].append(dict(id='task:'+t['id'],kind='blocked',role=t['role'],task=t['id'],detail=t['id']+' blocked: '+('; '.join(t['observed_blocker']['blockers']) if t.get('observed_blocker') else t['note']),url=t['refs'][0] if t['refs'] else None))
        p['briefing'] += [s for s in p.get('signals',{}).values() if not s['acknowledged']]
        return p
    def action(self,repo,a):
        if a.get('op')=='studio_review_report':
            from studio_home import PROJECT,report_projection
            receipt=a.get('receipt')
            if repo!=PROJECT or not isinstance(receipt,str) or not re.fullmatch(r'[0-9a-f]{64}',receipt):raise ValueError('Invalid report receipt')
            with self.lock,self.db:
                p=self.view(repo)
                r=next((r for r in report_projection(p) if r['receipt']==receipt),None)
                if r is None:raise ValueError('Report changed or unavailable; refresh before review')
                raw=self.get(repo);reviewed=raw.setdefault('studio_report_reviews',{})
                if receipt not in reviewed:
                    if len(reviewed)>=500:raise ValueError('Report review limit reached')
                    reviewed[receipt]=dict(url=r['url'],at=NOW(),role=r['role'],work_order=r['work_order'])
                    self.save(raw);self.event(repo,'studio report reviewed',r['work_order']+' report acknowledged by Director; no approval or activation')
            return
        if a.get('op')=='studio_handoff_select':
            from studio_home import PROJECT,ROLE_NAMES,queue_projection,report_projection
            role=a.get('role');ticket=a.get('work_order')
            if repo!=PROJECT or role not in ROLE_NAMES or not isinstance(ticket,str) or not re.fullmatch(r'STUDIO-[0-9a-f]{24}',ticket):raise ValueError('Invalid handoff selection')
            with self.lock,self.db:
                p=self.view(repo)
                matches=[q for q in queue_projection(p,report_projection(p)) if q.get('work_order')==ticket and q['role']==role]
                if len(matches)!=1 or matches[0]['return_report'] or matches[0]['return_conflict']:raise ValueError('Ticket is no longer uniquely awaiting activation')
                raw=self.get(repo);raw['studio_handoff']=dict(role=role,work_order=ticket,selected_at=NOW())
                self.save(raw);self.event(repo,'studio handoff selected',ticket+' selected for normal chat; no activation')
            return
        if a.get('op')=='studio_queue':
            from studio_home import PROJECT,ROLE_NAMES,queue_projection,report_projection,instruction_eligibility,instruction_key
            items=a.get('items')
            if repo!=PROJECT or not isinstance(items,list) or not 1<=len(items)<=4 or any(not isinstance(v,dict) or set(v)!={'role','prompt'} or v['role'] not in ROLE_NAMES or not isinstance(v['prompt'],str) or not 1<=len(v['prompt'].strip())<=4000 for v in items) or len({v['role'] for v in items})!=len(items):raise ValueError('Invalid scoped instruction batch')
            with self.lock,self.db:
                # Check the complete batch before any mutation. Pending repeats are
                # idempotent; returned, reviewed, conflicting and unlinked work is not reissued.
                view=self.view(repo);projected=queue_projection(view,report_projection(view))
                states=[instruction_eligibility(projected,v['role'],v['prompt']) for v in items]
                if any(state not in ('new','pending') for state in states):raise ValueError('Instruction already returned, conflicted or unlinked; prepare a distinct assignment')
                if all(state=='pending' for state in states):return
                p=self.get(repo);queue=p.setdefault('studio_outbox',[])
                for v,state in zip(items,states):
                    if state=='new':
                        prompt=v['prompt'].strip();key=instruction_key(repo,v['role'],prompt)
                        import secrets
                        ticket='STUDIO-'+secrets.token_hex(12)
                        queue.append(dict(id=key,role=v['role'],prompt=prompt,at=NOW(),state='queued-not-activated',work_order=ticket))
                if len(queue)>100:raise ValueError('Outbox capacity reached; reconcile before adding')
                self.save(p);self.event(repo,'studio outbox','Director queued instructions; no agent activated')
            return
        if a.get('op')=='director_dispatch_receipt':
            # Explicit human acknowledgement; no task state, activation or approval mutation.
            with self.lock,self.db:
                p=self.get(repo);role=a.get('role');prompt=a.get('prompt')
                if not isinstance(role,str) or role=='director' or role not in p['roles'] or not isinstance(prompt,str) or not prompt.strip() or len(prompt)>12000:raise ValueError('Invalid scoped manual dispatch receipt')
                key=hashlib.sha256((repo+'\\0'+role+'\\0'+prompt).encode()).hexdigest()
                receipts=p.setdefault('director_dispatch_receipts',[])
                if not any(r['id']==key for r in receipts):
                    receipts.append(dict(id=key,role=role,prompt=prompt,at=NOW(),state='director-reported-sent'))
                    p['director_dispatch_receipts']=receipts[-100:]
                    self.save(p);self.event(repo,'director manual dispatch',role+' prompt reported sent; execution unknown')
                return
        if a.get('op')=='configure_prefixes':
            with self.lock,self.db:
                p=self.get(repo);m=a.get('prefixes')
                if not isinstance(m,dict) or len(m)>40 or any(not re.fullmatch(r'[A-Z][A-Z0-9-]{0,40}',k) or v not in p['roles'] for k,v in m.items()):raise ValueError('Invalid project-local mapping')
                p['work_order_prefixes']=m;self.save(p);self.event(repo,'configuration','Updated project-local work-order role prefixes');return
        if a.get('op')=='dismiss_observation':
            with self.lock,self.db:
                p=self.get(repo);t=next((t for t in p['tasks'] if t['id']==a.get('id')),None);note=str(a.get('note','')).strip()
                if not t or not note or t.get('repository_review_completed'):raise ValueError('Evidence required; cannot reopen completed candidate review')
                for field in ('observed_delivery','observed_blocker'):
                    value=t.pop(field,None)
                    if value and value.get('id'):t.setdefault('dismissed_observations',[]).append(value['id'])
                self.save(p);self.event(repo,'director reconciliation',t['id']+' observation override | '+note[:500]);return
        if a.get('op')=='signal_handoff':
            with self.lock,self.db:
                p=self.get(repo);s=p.get('signals',{}).get(a.get('id'));note=str(a.get('note','')).strip()
                if not s or s['acknowledged'] or not note:raise ValueError('Unknown/already recorded observation or missing note')
                s.update(acknowledged=True,handoff_note=note[:1000],acknowledged_at=NOW());self.save(p);self.event(repo,'director manual handoff',s['detail']+' | '+note[:500]);return
        if a.get('op')=='transition' and a.get('state')=='submitted':
            with self.lock:
                p=self.get(repo);t=next((t for t in p['tasks'] if t['id']==a.get('id')),None)
                if t and not self.eligible(p,t):raise ValueError('Not eligible; review observed delivery/blocker/candidate')
        return super().action(repo,a)
