"""Read-only evidence-aware coordination and approval-prop projection."""
import json,re,hashlib
from lead_review import review_queue
from engine import Engine
PROJECT='flyingdurian/Monolith-Studio'
BASE='https://github.com/'+PROJECT+'/issues/4#issuecomment-'
def approval_desk(p):
    """Only an explicit recorded decision request can set the pending visual.
    Unreconciled report claims go to Lead; no decision or task is made here."""
    pending=[];held=[]
    for t in p['tasks']:
        d=t.get('dimensions',{})
        if d.get('readiness')!='await_decision' and t.get('state')!='approval':continue
        entry={'task':t['id'],'title':t['title'],'evidence':t.get('refs',[])[:1],'recorded_source':t.get('source','unknown')}
        if t.get('stale') or t.get('observed_blocker') or t.get('state')=='blocked' or not entry['evidence'] or d.get('creative_acceptance') in ('accepted','rejected'):
            held.append(entry);continue
        pending.append(entry)
    claims=[dict(task=s['task'],url=s.get('url'),detail=s['detail']) for s in p.get('signals',{}).values() if s.get('kind')=='approval_request' and not s.get('acknowledged')]
    return {'visual_state':'pending-review' if pending else 'normal','recorded_requests':pending,'held_requests':held,'unreconciled_claims':claims,'notice':'Recorded request indicator only; opening or previewing a document does not approve it.'}
def report_inbox(p,h):
    """Observe exact, current-plan reports from canonical issue comments only.
    Never dispatch, validate files, close assignments, accept or integrate."""
    current={a['id']:a for a in h['parallel']}
    candidates={}
    for row in p.get('records',[]):
        url=str(row.get('url',''))
        if row.get('kind')!='comment' or not re.fullmatch(re.escape(BASE)+r'[0-9]+',url):continue
        blocks=re.findall(r'(?:^|\n)'+chr(96)*3+r'monolith-handoff[ \t]*\n(.*?)\n'+chr(96)*3+r'(?:\n|$)',str(row.get('body','')),re.S)
        if len(blocks)!=1 or len(blocks[0])>8192:continue
        try:x=json.loads(blocks[0])
        except (ValueError,TypeError):continue
        if not isinstance(x,dict) or set(x)!={'version','plan','action','outcome','artifact','summary'} or x.get('version')!='1.0' or x.get('plan')!=h['id']:continue
        action=x.get('action');a=current.get(action) if isinstance(action,str) else None
        if not a or a.get('reconciled_result'):continue
        if x['outcome'] not in ('delivered','blocked') or not isinstance(x['summary'],str) or not x['summary'].strip() or len(x['summary'])>1000:continue
        f=x['artifact']
        if f is None:
            if x['outcome']!='blocked':continue
        elif not isinstance(f,dict) or set(f)!={'name','sha256','bytes'} or not isinstance(f['name'],str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,199}',f['name']) or not isinstance(f['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',f['sha256']) or type(f['bytes']) is not int or not 0<f['bytes']<=200*1024*1024:continue
        digest=hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        item={'action':action,'outcome':x['outcome'],'artifact':f,'summary':x['summary'],'url':url,'claim_sha256':digest,'dispatch_confirmed':bool(a.get('manual_record')),'status':'unverified-claim'}
        candidates.setdefault(action,{})[digest]=item
    out=[]
    for action,items in sorted(candidates.items()):
        for x in items.values():out.append({**x,'conflicting_claims':len(items)>1})
    return out

def assignment_reconciliation(p,h):
    """Closure of a bounded handoff is not completion of the parent art order."""
    if p.get('repo')!=PROJECT or h is None or h.get('project')!=PROJECT:return None
    parent=next((t for t in p['tasks'] if t['id']=='MON-ART-003'),None)
    actions=[dict(id=a['id'],sent=bool(a.get('manual_record')),result=a['reconciled_result']['status'] if a.get('reconciled_result') else None,evidence=a['reconciled_result']['evidence'] if a.get('reconciled_result') else None) for a in h['parallel']]
    closed=bool(actions) and all(a['sent'] and a['result'] for a in actions)
    return dict(parent=dict(id=parent['id'],state=parent['state'],readiness=parent.get('dimensions',{}).get('readiness','unknown'),creative_acceptance=parent.get('dimensions',{}).get('creative_acceptance','unknown'),eligible=bool(parent.get('eligible')),evidence=parent.get('refs',[])[:1]) if parent else None,plan=h['id'],current_plan_closed=closed,actions=actions,notice='Bounded specialist closure does not complete the overall production order, accept artwork, or authorize movement. No inferred live activity.')

def briefing(p,h,registry_rows=None):
    if p['repo']!=PROJECT or h is None:return None
    lanes=[]
    for a in h['parallel']:
        record=a.get('manual_record');result=a.get('reconciled_result')
        lanes.append(dict(id=a['id'],owner=a.get('owner','Pixel Art Director' if a['id']=='ART-B' else 'Character Animator capability trial'),status=result['status'] if result else 'prompt-sent-result-pending' if record else 'dispatch-needed',evidence=result['evidence'] if result else record.get('evidence',h['evidence']) if record else h['evidence'],next_action=result['detail'] if result else 'Lead reviews individual delivery or blocker' if record else 'Director manually submits existing prompt',private_execution='unknown'))
    lanes.append(dict(id='ENG-B',owner='Lead Developer',status='checkpoint-implemented',evidence=BASE+'7431541181',next_action='Continue independent engineering; reconcile exact incoming results',private_execution='not tracked'))
    inbox=report_inbox(p,h)
    queue=review_queue(p,h,inbox,registry_rows)
    waiting=h.get('awaiting_results',[])
    next_action='Send only the remaining authorized prompts, then return to Lead immediately.' if not h['all_sent'] else 'Notify Lead on result or blocker: '+', '.join(waiting)+'. Independent engineering need not wait.' if waiting else 'All current specialist results reconciled. No activation or Director decision needed. Continue independent Lead work during an active turn; no resend.'
    approvals=approval_desk(p)
    if h['all_sent'] and not waiting and approvals['recorded_requests']:next_action='Inspect recorded Director decision requests; current specialist closure does not resolve them.'
    if queue['verified_pending']:next_action='Lead technical review pending for '+', '.join(queue['verified_pending'])+'; no creative decision requested.'
    elif inbox:next_action='Send Lead the report evidence for reconciliation; do not treat claims as verified or resend prompts.'
    return {'assignment_reconciliation':assignment_reconciliation(p,h),'lead_review':queue,'report_inbox':inbox,'lanes':lanes,'completed':h.get('history',[]),'director_next':next_action,'blocked':[dict(id='ART-C',reason='Organic full-body animation quality gate not met',evidence=BASE+'7431212918'),dict(id='ENG-C',reason='Eligible directional gait and verified animated clearance absent',evidence=BASE+'7430909475'),dict(id='GATE-B',reason='Integrated evidence and explicit Director authorization absent',evidence=BASE+'7430909475')],'approval_desk':approvals,'production_navigation':False,'note':'Revision-scoped Lead handoff and verified receipt records. Private execution unknown; report claims require reconciliation.'}


def readiness_diagnostics(p):
    """Explain the existing eligibility projection, never authorize a transition.
    Dependencies are recorded gates, not an independent validation of deliverables.
    Multiple blockers may apply; stale/observed evidence is never promoted.
    """
    tasks=p['tasks'];by_id={t['id']:t for t in tasks};rows=[]
    for t in tasks:
        reasons=[];deps=[];d=t.get('dimensions',{});ready=d.get('readiness','unknown')
        if t['state']!='ready':reasons.append('Recorded state: '+t['state'])
        if t.get('stale'):reasons.append('Record is stale; reconcile current evidence')
        if ready in ('await_delivery','await_review','await_dependency','await_decision','no_action'):reasons.append('Recorded readiness: '+ready.replace('_',' '))
        if t.get('observed_delivery'):reasons.append('Delivery observation requires Lead reconciliation')
        if t.get('observed_blocker'):reasons.append('Reported blocker requires reconciliation')
        if t.get('repository_review_completed'):reasons.append('Repository review already completed')
        for dep in t.get('deps',[]):
            key,_,gate=dep.partition('@');gate=gate or 'integrated';other=by_id.get(key);met=Engine.dep_met(p,dep)
            deps.append(dict(task=key,gate=gate,recorded_state=other['state'] if other else 'missing',met=met))
            if not met:reasons.append('Dependency '+key+' requires '+gate)
        busy=[x['id'] for x in tasks if x['id']!=t['id'] and x['role']==t['role'] and x['state'] in ('submitted','working')]
        if busy:reasons.append('Same role has recorded active order: '+', '.join(busy))
        if t['id']=='QA-004' and p.get('candidate_history'):reasons.append('Use exact candidate-specific QA order')
        requirement=t.get('candidate_dependency')
        if requirement:
            c=next((c for c in p.get('candidate_history',[]) if c['id']==requirement),None)
            if not c or not c.get('delivery_confirmed'):reasons.append('Exact candidate delivery not confirmed')
            elif c.get('qa_reviewed'):reasons.append('Exact candidate already reviewed')
        eligible=bool(t.get('eligible'))
        if not eligible and not reasons:reasons.append('Activation unavailable; reconcile eligibility with Lead')
        if eligible:reasons=['Existing activation rules permit manual submission; confirm conversation is not already active']
        rows.append(dict(task=t['id'],eligible=eligible,reasons=reasons,dependencies=deps,recorded_state=t['state'],readiness=ready))
    return dict(project=p['repo'],rows=rows,eligible_count=sum(r['eligible'] for r in rows),total=len(rows),notice='Read-only explanation of recorded activation rules. No live agent status, independent validation or approval implied.')
