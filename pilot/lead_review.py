"""Exact verified delivery receipts awaiting independent technical review.
Trusted Lead CLI only; no HTTP write endpoint or automatic acceptance.
"""
import argparse,copy,json,re
from pathlib import Path
from engine import NOW
from director_handoff import PLAN,handoff_view
from art_registry import Registry,disposition

PROJECT=PLAN['project']

def _claim(p,h,action,claim_sha):
    # Local import prevents a cycle: briefing is also a consumer of this queue.
    from workflow_briefing import report_inbox
    if not h or not re.fullmatch(r'[a-f0-9]{64}',str(claim_sha)):raise ValueError('Exact current claim required')
    rows=[x for x in report_inbox(p,h) if x['action']==action]
    if len(rows)!=1 or rows[0]['claim_sha256']!=claim_sha:raise ValueError('Missing, changed or conflicting current report claim')
    x=rows[0]
    if not x['dispatch_confirmed'] or x['outcome']!='delivered' or not x['artifact']:raise ValueError('Dispatched delivery claim required')
    if p.get('sync_phase') in ('failed','fetching'):raise ValueError('Refresh incomplete repository snapshot before receipt')
    return x

def receive_verified(engine,registry,project,rev,action,claim_sha,batch_id):
    """Revalidate registered archive/installed bytes then associate exact current claim.
    Does not execute source scripts, select scene, record technical integration,
    mark work completed, or change creative disposition.
    """
    if project!=PROJECT:raise ValueError('Wrong project')
    with engine.lock:
        p=engine.view(project);h=handoff_view(engine,project)
        if h['revision']!=rev:raise ValueError('Stale plan revision')
        claim=_claim(p,h,action,claim_sha);artifact=claim['artifact']
        if artifact['name']!=batch_id+'.zip':raise ValueError('Canonical batch filename mismatch')
    # Byte-heavy verification outside the engine lock. Never rely on the registry summary alone.
    matches=[r for r in registry.list(project) if r['id']==batch_id and r['archive_sha256']==artifact['sha256']]
    if len(matches)!=1:raise ValueError('Register exact archive before Lead receipt')
    row,_=registry.verify(batch_id,artifact['sha256'])
    row=disposition(row)
    if row['project']!=project or row['assignment']!='MON-ART-003' or row['archive_bytes']!=artifact['bytes'] or row['creative_status']!='review-only' or row['runtime_hold']:raise ValueError('Archive identity, bytes or creative gate mismatch')
    # ART-D is an explicitly source-only static interactions package.
    if action in ('ART-D','ART-E') and (row['stage']!='interactions' or row['scene'] is not None):raise ValueError(action+' requires a source-only interactions batch')
    evidence={'action':action,'claim_sha256':claim_sha,'report_url':claim['url'],'batch_id':batch_id,'archive_sha256':row['archive_sha256'],'archive_bytes':row['archive_bytes'],'verified_files':row['verified_files'],'stage':row['stage'],'creative_status':'review-only'}
    with engine.lock,engine.db:
        p=engine.view(project);h=handoff_view(engine,project)
        if h['revision']!=rev:raise ValueError('Plan changed during verification')
        again=_claim(p,h,action,claim_sha)
        if again['artifact']!=artifact:raise ValueError('Report changed during verification')
        # Persist only project data, never the extra records/history from view().
        p=engine.get(project);bucket=p.setdefault('lead_delivery_receipts',{}).setdefault(rev,{});old=bucket.get(action)
        if old:
            if {k:v for k,v in old.items() if k not in ('verified_at','report_url')}!={k:v for k,v in evidence.items() if k!='report_url'}:raise ValueError('Conflicting immutable receipt; Lead must reconcile explicitly')
            return copy.deepcopy(old)
        evidence['verified_at']=NOW();bucket[action]=evidence
        engine.save(p);engine.event(project,'verified delivery receipt',action+' · '+batch_id+' · '+row['archive_sha256']+' · awaiting technical review')
        return copy.deepcopy(evidence)

def review_queue(p,h,inbox,registry_rows=None):
    """Read-only projection; registered/verified at receipt time, not live file attestation.
    registry_rows=None means registry not supplied: hold any existing receipt.
    """
    if p.get('repo')!=PROJECT or not h:return None
    receipts=p.get('lead_delivery_receipts',{}).get(h['revision'],{})
    current={a['id']:a for a in h['parallel']}
    rows=[];eligible=[]
    for action,a in current.items():
        if a.get('reconciled_result'):continue
        claims=[x for x in inbox if x['action']==action];rec=receipts.get(action)
        if not claims and not rec:continue
        item={'action':action,'claims':claims,'receipt':rec,'status':'unverified-claim'}
        if len(claims)>1:item['status']='conflicting-claims'
        elif not a.get('manual_record'):item['status']='dispatch-not-recorded'
        elif rec:
            match=claims and claims[0]['claim_sha256']==rec['claim_sha256'] and claims[0]['outcome']=='delivered'
            registry_ok=registry_rows is not None and any(r['id']==rec['batch_id'] and r['archive_sha256']==rec['archive_sha256'] and r['creative_status']=='review-only' and not r.get('runtime_hold') for r in registry_rows)
            if not match:item['status']='receipt-claim-not-currently-visible'
            elif not registry_ok:item['status']='receipt-registry-unavailable-or-held'
            elif p.get('sync_phase') in ('failed','fetching'):item['status']='receipt-snapshot-incomplete'
            else:
                item['status']='verified-awaiting-lead-review';eligible.append(action)
        elif claims[0]['outcome']=='blocked':item['status']='reported-blocker'
        rows.append(item)
    return {'visual_state':'delivery-awaiting-lead-review' if eligible else 'normal','verified_pending':eligible,'items':rows,'notice':'Verified receipt is not technical integration or creative acceptance. Current registry dispositions checked; files are not rehashed on every view. Opening the workstation is inspection only.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,required=True);p.add_argument('--art-store',type=Path,required=True);p.add_argument('--revision',required=True);p.add_argument('--action',required=True);p.add_argument('--claim-sha256',required=True);p.add_argument('--batch',required=True)
    a=p.parse_args()
    from coordination import CoordinationStudio
    engine=CoordinationStudio(a.data_dir/'studio.sqlite')
    try:print(json.dumps(receive_verified(engine,Registry(a.art_store),PROJECT,a.revision,a.action,a.claim_sha256,a.batch),indent=2))
    finally:engine.db.close()
if __name__=='__main__':main()
