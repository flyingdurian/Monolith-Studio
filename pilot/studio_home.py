"""Director-only hosted management home. Shared architecture, independent records."""
from pathlib import Path
from urllib.parse import parse_qs
from datetime import datetime,timezone
import json
PROJECT='flyingdurian/Monolith-Studio'
STAFF=(
 ('lead','Lead Developer','lead-top','configured'),
 ('pixel-art','Pixel Art Director','lower-2','configured'),
 ('qa-trial','Independent QA / Release Tester','lower-5','specialist trial'),
 ('animation-trial','Character Animator / Technical Animation Artist','upper-2','specialist trial'),
)
DIRECTOR='director'
ROLE_NAMES={k:n for k,n,_,_ in STAFF}
ROOT=Path(__file__).resolve().parent
ART_KEYS={'approved-base','stage-lower-2-state-neutral','stage-lower-2-state-focused'}

def recent_key(r):return str(r.get('updated') or '')
def summarize(p,review,fetch_enabled):
    stage=review.public['stage']
    members=[]
    for role,name,bay,appointment in STAFF:
        tasks=[t for t in p.get('tasks',[]) if t['role']==role]
        t=next((t for t in tasks if t.get('state')=='blocked'),None) or next((t for t in tasks if t.get('state') in ('working','submitted','approval','delivered') and not t.get('repository_review_completed')),None) or (tasks[-1] if tasks else None)
        state='unknown'
        if t:
            d=t.get('dimensions',{})
            state=('stale' if t.get('stale') else 'blocked' if t.get('observed_blocker') or t.get('state')=='blocked' else 'decision' if d.get('readiness')=='await_decision' else 'review' if t.get('observed_delivery') or d.get('readiness')=='await_review' else 'ready' if t.get('eligible') else d.get('assignment') or t.get('state') or 'unknown')
        if appointment=='specialist trial' and not t:state='trial-held'
        members.append(dict(role=role,name=name,bay=bay,appointment=appointment,state=state,task=t,art=role=='pixel-art'))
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
    actions.sort(key=lambda x:{'decision':0,'blocker':1,'review':2,'assignment':3}[x['kind']])
    records=sorted(p.get('records',[]),key=recent_key,reverse=True)
    records=[{k:r.get(k) for k in ('key','kind','title','state','updated','url','body','report')} for r in records[:100]]
    geometry={k:{'rect':v['rect'],'label':v['label']} for k,v in stage['bays'].items()}
    art=stage['bays']['lower-2']
    return dict(project=PROJECT,name='Monolith Studio',members=members,capacity=10,vacant=6,geometry=geometry,
        size=review.public['size'],art=dict(bay='lower-2',insert=art['insert'],states={k:v['asset'] for k,v in art['states'].items() if v['asset'] in ART_KEYS}),
        actions=actions,tasks=tasks,records=records,outbox=p.get('studio_outbox',[]),sync=p.get('sync'),sync_attempt=p.get('sync_attempt'),sync_error=bool(p.get('sync_error')),sync_enabled=fetch_enabled)

def wrap(app,engine,review,nonce,fetch=None):
    def wsgi(env,start):
        path=env.get('PATH_INFO','');method=env['REQUEST_METHOD'];scopes=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True).get('project',[])
        def response(data,status='200 OK',mime='application/json'):
            if not isinstance(data,bytes):data=json.dumps(data).encode()
            start(status,[('Content-Type',mime),('Content-Length',str(len(data)))]);return [data]
        if method=='GET' and path=='/':return response((ROOT/'studio_home.html').read_bytes(),mime='text/html; charset=utf-8')
        if method=='GET' and path=='/api/home':
            if scopes!=[PROJECT]:return response({'error':'Monolith scope required'},'404 Not Found')
            return response({**summarize(engine.view(PROJECT),review,fetch is not None),'token':nonce})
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
