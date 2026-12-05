"""Read-only evidence-aware coordination and approval-prop projection."""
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
def briefing(p,h):
    if p['repo']!=PROJECT or h is None:return None
    lanes=[]
    for a in h['parallel']:
        record=a.get('manual_record');result=a.get('reconciled_result')
        lanes.append(dict(id=a['id'],owner='Pixel Art Director' if a['id']=='ART-B' else 'Character Animator capability trial',status=result['status'] if result else 'prompt-sent-result-pending' if record else 'dispatch-needed',evidence=result['evidence'] if result else record.get('evidence',h['evidence']) if record else h['evidence'],next_action=result['detail'] if result else 'Lead reviews individual delivery or blocker' if record else 'Director manually submits existing prompt',private_execution='unknown'))
    lanes.append(dict(id='ENG-B',owner='Lead Developer',status='checkpoint-implemented',evidence=BASE+'7431504346',next_action='Review incoming specialist evidence independently; continue remaining engineering',private_execution='not tracked'))
    return {'lanes':lanes,'director_next':('Notify Lead on outstanding ART-B delivery or blocker. CAP-A trial closed; no repeat activation.' if any(a.get('reconciled_result') for a in h['parallel']) else 'Notify Lead when either specialist reports a result or blocker; no need to wait for both.') if h['all_sent'] else 'Send only the remaining authorized prompts, then return to Lead immediately.','blocked':[dict(id='ART-C',reason='Organic full-body animation quality gate not met',evidence=BASE+'7431212918'),dict(id='ENG-C',reason='Eligible directional gait and verified animated clearance absent',evidence=BASE+'7430909475'),dict(id='GATE-B',reason='Integrated evidence and explicit Director authorization absent',evidence=BASE+'7430909475')],'approval_desk':approval_desk(p),'production_navigation':False,'note':'Curated Lead checkpoint plus manual dispatch records; later specialist reports require reconciliation. No live agent telemetry.'}
