"""Director-only hosted management home. Shared architecture, independent records."""
from pathlib import Path
from urllib.parse import parse_qs
from datetime import datetime,timezone
import json,re,hashlib,os
PROJECT='flyingdurian/Monolith-Studio'
STAFF=(
 ('lead','Lead Developer','lead-top','configured'),
 ('pixel-art','Pixel Art Director','lower-2','configured'),
 ('qa-trial','Independent QA / Release Tester','lower-5','specialist trial'),
 ('animation-trial','Character Animator / Technical Animation Artist','upper-2','specialist trial'),
)
DIRECTOR='director'
PORTRAIT_KEYS={'lead':'lead-developer-neutral','director':'creative-director-neutral'}
ROLE_NAMES={k:n for k,n,_,_ in STAFF}
ROOT=Path(__file__).resolve().parent
ART_KEYS={'approved-base','stage-lower-2-state-neutral','stage-lower-2-state-focused'}

def plugin_url():
    v=os.environ.get('MONOLITH_PLUGIN_URL','')
    return v if re.fullmatch(r'https://chatgpt\.com/plugins/plugins_[a-f0-9]{32}',v) else 'https://chatgpt.com/plugins'

def recent_key(r):return str(r.get('updated') or '')
def parse_studio_report(row):
    """Canonical issue claims, not authenticated individual agent telemetry."""
    url=row.get('url')
    if row.get('kind')!='comment' or not isinstance(url,str) or not re.fullmatch(r'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-[0-9]+',url):return None
    fence=chr(96)*3
    blocks=re.findall(r'(?:^|\n)'+fence+r'monolith-studio-report[ \t]*\n(.*?)\n'+fence+r'(?:\n|$)',str(row.get('body','')),re.S)
    if len(blocks)!=1 or len(blocks[0])>10000:return None
    try:
        x=json.loads(blocks[0])
        if not isinstance(x,dict) or set(x)!={'version','project','role','work_order','state','summary','next_action','blockers','deliveries','assignments'} or x['version']!='1' or x['project']!=PROJECT or x['role'] not in ROLE_NAMES:return None
        if x['state'] not in ('working','blocked','delivered','review','decision','ready','completed','break','idle','waiting'):return None
        if any(not isinstance(x[k],str) or not 1<=len(x[k].strip())<=1200 for k in ('summary','next_action')) or not isinstance(x['work_order'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',x['work_order']):return None
        for k in ('blockers','deliveries'):
            if not isinstance(x[k],list) or len(x[k])>10 or any(not isinstance(v,str) or not 1<=len(v.strip())<=500 for v in x[k]):return None
        if x['state']=='blocked' and not x['blockers'] or x['state']=='delivered' and not x['deliveries']:return None
        a=x['assignments']
        if not isinstance(a,list) or len(a)>4 or a and x['role']!='lead':return None
        if any(not isinstance(v,dict) or set(v)!={'role','prompt'} or v['role'] not in ROLE_NAMES or not isinstance(v['prompt'],str) or not 1<=len(v['prompt'].strip())<=1800 for v in a) or len({v['role'] for v in a})!=len(a):return None
        stamp=datetime.fromisoformat(str(row['updated']).replace('Z','+00:00'))
        age=(datetime.now(timezone.utc)-stamp).total_seconds()
        if age < -300:return None
        digest=hashlib.sha256(json.dumps([url,row['updated'],x],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return {**x,'url':url,'updated':row['updated'],'stale':age>86400,'receipt':digest,'provenance':'repository-reported claim'}
    except (TypeError,ValueError,KeyError):return None

def latest_reports(records):
    reports={}
    for row in sorted(records,key=recent_key,reverse=True):
        report=parse_studio_report(row)
        if report:reports.setdefault(report['role'],report)
    return reports

def report_projection(p):
    """Exact content-bound review receipts; repository claims are never execution proof."""
    reviewed=p.get('studio_report_reviews',{})
    result=[]
    for row in sorted(p.get('records',[]),key=recent_key,reverse=True):
        r=parse_studio_report(row)
        if r:
            result.append({**r,'reviewed':r['receipt'] in reviewed})
    return result

def queue_projection(p,reports):
    """Correlate exact public work orders and role, never private queue identifiers.
    Legacy items are not guessed. Conflicting reports remain reviewable claims."""
    out=[]
    for q in p.get('studio_outbox',[]):
        ticket=q.get('work_order')
        matches=[]
        if ticket:
            try:
                start=datetime.fromisoformat(q['at'].replace('Z','+00:00'))
                matches=[r for r in reports if r['work_order']==ticket and r['role']==q['role'] and datetime.fromisoformat(r['updated'].replace('Z','+00:00'))>=start]
            except (ValueError,TypeError,KeyError):pass
        returned=matches[0] if len(matches)==1 else None
        lifecycle=('legacy' if not ticket else 'conflict' if len(matches)>1 else 'reviewed' if returned and returned['reviewed'] else 'returned' if returned else 'pending')
        out.append({**q,'return_report':returned,'return_conflict':len(matches)>1,'lifecycle':lifecycle})
    return out

def instruction_key(repo,role,prompt):
    """Preserve the existing content-addressed outbox identity."""
    return hashlib.sha256((repo+'\\0'+role+'\\0'+prompt.strip()).encode()).hexdigest()

def instruction_eligibility(queue,role,prompt):
    """Classify an exact instruction without mutating or reissuing a ticket."""
    if not isinstance(prompt,str) or not prompt.strip():return 'empty'
    key=instruction_key(PROJECT,role,prompt)
    matches=[q for q in queue if q.get('id')==key or (q.get('role')==role and isinstance(q.get('prompt'),str) and q['prompt'].strip()==prompt.strip())]
    if not matches:return 'new'
    if len(matches)!=1 or matches[0].get('role')!=role:return 'conflict'
    return matches[0]['lifecycle']

def suggestions(members,actions,reports):
    """Deterministic context-grounded drafts; never authorize or execute work."""
    plan=reports.get('lead')
    proposed={v['role']:v['prompt'] for v in plan['assignments']} if plan and not plan['stale'] else {}
    drafts={}
    for m in members:
        role=m['role'];r=m.get('report');task=m.get('task')
        if role in proposed:
            prompt=proposed[role]
        elif role=='lead':
            points='; '.join(a['task']+' ('+a['kind']+') '+a['title'][:220] for a in actions[:5]) or 'No reconciled current action in the cached records.'
            prompt='Review canonical issue #4 and current draft PR #7 for Monolith Studio. Reconcile these recorded items: '+points+'. Check actual deliveries, Director feedback and blockers. Return the next bounded assignments with individual role-specific instructions; do not repeat completed work. Report any decision or activation blocker.'
        elif r and not r['stale'] and not r['reviewed']:
            prompt='Review your latest Monolith Studio checkpoint '+r['work_order']+' ('+r['url']+'). '+r['next_action']+' Confirm whether the action is still authorized and necessary; do not repeat completed work or expand scope. If blocked, report the precise dependency.'
        elif task and not task.get('stale'):
            prompt='Reconcile '+task['id']+' — '+task['title'][:250]+' against canonical issue #4. Verify actual status and delivery evidence. Only continue already-authorized work; otherwise report what the Lead must decide.'
        else:
            prompt='Review your last authorized Monolith Studio assignment and canonical issue #4. Report the most recent verified delivery, unresolved blocker and next appropriate action. This is a status reconciliation only; do not start new production, repeat a closed trial or claim a permanent role.'
        drafts[role]=prompt[:3500]+'\nReturn the structured report in docs/STUDIO-REPORT-1.md. Preserve private assets and existing creative approval gates.'
    return drafts, list(proposed) or ['lead']

def current_handoff(p,queue):
    """A short-lived explicit owner selection, not a permission to run."""
    h=p.get('studio_handoff')
    if not isinstance(h,dict):return None
    try:
        age=(datetime.now(timezone.utc)-datetime.fromisoformat(h['selected_at'].replace('Z','+00:00'))).total_seconds()
        if not -5<=age<=900:return None
        matches=[q for q in queue if q.get('work_order')==h['work_order'] and q['role']==h['role']]
        return h if len(matches)==1 and not matches[0]['return_report'] and not matches[0]['return_conflict'] else None
    except (KeyError,ValueError,TypeError):return None

def summarize(p,review,fetch_enabled):
    stage=review.public['stage']
    all_reports=report_projection(p)
    reports={}
    for r in all_reports:reports.setdefault(r['role'],r)
    members=[]
    for role,name,bay,appointment in STAFF:
        tasks=[t for t in p.get('tasks',[]) if t['role']==role]
        t=next((t for t in tasks if t.get('state')=='blocked'),None) or next((t for t in tasks if t.get('state') in ('working','submitted','approval','delivered') and not t.get('repository_review_completed')),None) or (tasks[-1] if tasks else None)
        state='unknown'
        if t:
            d=t.get('dimensions',{})
            state=('stale' if t.get('stale') else 'blocked' if t.get('observed_blocker') or t.get('state')=='blocked' else 'decision' if d.get('readiness')=='await_decision' else 'review' if t.get('observed_delivery') or d.get('readiness')=='await_review' else 'ready' if t.get('eligible') else d.get('assignment') or t.get('state') or 'unknown')
        if appointment=='specialist trial' and not t:state='trial-held'
        report=reports.get(role)
        if report and state not in ('blocked','decision'):
            state='stale' if report['stale'] else 'reviewed' if report['reviewed'] and report['state'] in ('review','delivered') else report['state']
        members.append(dict(role=role,name=name,bay=bay,appointment=appointment,state=state,task=t,report=report,art=role=='pixel-art'))
    tasks=p.get('tasks',[])
    actions=[]
    for t in tasks:
        if t.get('stale'):continue
        d=t.get('dimensions',{})
        if t.get('state')=='blocked' or t.get('observed_blocker'):kind='blocker'
        elif d.get('readiness')=='await_decision' and t.get('refs') and d.get('creative_acceptance') not in ('accepted','rejected'):kind='decision'
        elif t.get('observed_delivery') or d.get('readiness')=='await_review':kind='review'
        elif t.get('eligible'):kind='assignment'
        else:continue
        actions.append(dict(kind=kind,task=t['id'],role=t['role'],title=t['title'],refs=t.get('refs',[])[:3]))
    for r in all_reports:
        role=r['role']
        if r['stale'] or r['reviewed']:continue
        kind={'blocked':'blocker','delivered':'review','review':'review','decision':'decision','ready':'assignment'}.get(r['state'])
        if kind and not any(a['role']==role and a['task']==r['work_order'] for a in actions):
            actions.append(dict(kind=kind,task=r['work_order'],role=role,title=r['summary'],refs=[r['url']],next_action=r['next_action'],reported=True,receipt=r['receipt']))
    actions.sort(key=lambda x:{'decision':0,'blocker':1,'review':2,'assignment':3}[x['kind']])
    records=sorted(p.get('records',[]),key=recent_key,reverse=True)
    by_url={r['url']:r for r in all_reports}
    records=[{**{k:r.get(k) for k in ('key','kind','title','state','updated','url','body','report')},'studio_report':by_url.get(r.get('url'))} for r in records[:100]]
    geometry={k:{'rect':v['rect'],'label':v['label']} for k,v in stage['bays'].items()}
    art=stage['bays']['lower-2']
    drafts,recipients=suggestions(members,actions,reports)
    queue=queue_projection(p,all_reports)
    draft_eligibility={role:instruction_eligibility(queue,role,prompt) for role,prompt in drafts.items()}
    pending=[q for q in queue if q.get('work_order') and not q['return_report'] and not q['return_conflict']]
    conflicts=[q for q in queue if q['return_conflict']]
    legacy=[q for q in queue if not q.get('work_order')]
    latest_reviewed=next((r for r in all_reports if r['reviewed']),None)
    return dict(project=PROJECT,name='Monolith Studio',members=members,capacity=10,vacant=6,geometry=geometry,drafts=drafts,draft_eligibility=draft_eligibility,suggested_recipients=recipients,
        size=review.public['size'],art=dict(bay='lower-2',insert=art['insert'],states={k:v['asset'] for k,v in art['states'].items() if v['asset'] in ART_KEYS}),
        actions=actions,tasks=tasks,records=records,reports=list(reports.values()),return_reports=all_reports[:100],outbox=queue,handoff=current_handoff(p,queue),queue_summary=dict(pending=len(pending),conflicts=len(conflicts),legacy=len(legacy),returned=sum(bool(q['return_report']) for q in queue)),latest_reviewed=latest_reviewed,sync=p.get('sync'),sync_attempt=p.get('sync_attempt'),sync_error=bool(p.get('sync_error')),sync_enabled=fetch_enabled)

def wrap(app,engine,review,nonce,fetch=None,hq=None):
    portraits={role:key for role,key in PORTRAIT_KEYS.items() if hq is not None and hq.project==PROJECT and key in hq.files}
    def wsgi(env,start):
        path=env.get('PATH_INFO','');method=env['REQUEST_METHOD'];scopes=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True).get('project',[])
        def response(data,status='200 OK',mime='application/json'):
            if not isinstance(data,bytes):data=json.dumps(data).encode()
            start(status,[('Content-Type',mime),('Content-Length',str(len(data)))]);return [data]
        if method=='GET' and path=='/':return response((ROOT/'studio_home.html').read_bytes(),mime='text/html; charset=utf-8')
        if method=='GET' and path=='/api/home':
            if scopes!=[PROJECT]:return response({'error':'Monolith scope required'},'404 Not Found')
            return response({**summarize(engine.view(PROJECT),review,fetch is not None),'token':nonce,'plugin_url':plugin_url(),'portraits':portraits})
        if method=='GET' and path.startswith('/home-portraits/'):
            role=path[len('/home-portraits/'):]
            if scopes!=[PROJECT] or role not in portraits:return response({'error':'Not found'},'404 Not Found')
            return response(hq.files[portraits[role]],mime='image/png')
        if method=='GET' and path.startswith('/home-assets/'):
            key=path[len('/home-assets/'):]
            if scopes!=[PROJECT] or key not in ART_KEYS or key not in review.files:return response({'error':'Not found'},'404 Not Found')
            return response(review.files[key],mime='image/png')
        if method=='POST' and path=='/api/sync' and scopes==[PROJECT]:
            # HostedApplication serializes requests and validates origin, scope and nonce.
            # Multiple tabs cannot multiply the upstream polling rate.
            p=engine.get(PROJECT);last=p.get('sync_attempt')
            try:age=(datetime.now(timezone.utc)-datetime.fromisoformat(last.replace('Z','+00:00'))).total_seconds()
            except (ValueError,TypeError,AttributeError):age=1e9
            if age<(300 if p.get('sync_error') else 60):
                return response({'refresh':'cooldown'})
        return app(env,start)
    return wsgi
