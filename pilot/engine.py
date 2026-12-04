"""Local coordination authority. No model calls, no repository writes."""
import json, sqlite3, re, urllib.request, urllib.parse, urllib.error, datetime, threading, time
from pathlib import Path
from protocol11 import parse_v11
NOW=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
STATES={'unknown','ready','submitted','working','delivered','validated','integrated','blocked','approval','accepted'}
TRANS={'unknown':{'ready','blocked'},'ready':{'submitted','blocked'},'submitted':{'working','delivered','blocked'},'working':{'delivered','blocked'},'delivered':{'validated','blocked'},'validated':{'integrated','blocked'},'integrated':{'approval','blocked'},'approval':{'accepted','blocked'},'blocked':{'ready','unknown'},'accepted':set()}
REPO=re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')
PREFIX={'ENGINE':'lead','ART':'art','AUDIO':'audio','SIM':'sim','QA':'qa','WORLD':'world','GAMEPLAY':'gameplay','DESIGN':'gameplay'}
FIELDS={'version','project','department','work_order','issue','status','dependencies','deliverables','validation','blockers','next_action','approval_required'}
def parse_report(body,repo,issue):
    m=re.findall(r'```monolith-report\s*\n(.*?)\n```',body or '',re.S)
    if len(m)!=1:return None
    try:
        x=json.loads(m[0]);
        if isinstance(x,dict) and x.get('version')=='1.1':return parse_v11(x,repo,issue)
        assert isinstance(x,dict) and set(x)==FIELDS
        assert x['version']=='1.0' and x['project']==repo and type(x['issue']) is int and x['issue']==issue
        assert all(isinstance(x[k],str) and 0<len(x[k])<=2000 for k in ('department','work_order','next_action'))
        assert x['status'] in {'working','delivered','validated','integrated','blocked','approval','accepted'}
        assert all(isinstance(x[k],list) and len(x[k])<=50 and all(isinstance(y,str) and 0<len(y)<=2000 for y in x[k]) for k in ('dependencies','deliverables','validation','blockers'))
        assert type(x['approval_required']) is bool
        assert x['status']!='blocked' or x['blockers']; assert x['status']!='delivered' or x['deliverables']; assert x['status']!='validated' or x['validation']
        return x
    except (ValueError,TypeError,KeyError,AssertionError):return None
class Engine:
    def __init__(self,path):
        self.lock=threading.RLock();self.db=sqlite3.connect(path,check_same_thread=False);self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS projects(repo TEXT PRIMARY KEY, data TEXT NOT NULL); CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, repo TEXT, at TEXT, kind TEXT, detail TEXT); CREATE TABLE IF NOT EXISTS records(repo TEXT, key TEXT, data TEXT, PRIMARY KEY(repo,key));''')
    def get(self,repo):
        row=self.db.execute('SELECT data FROM projects WHERE repo=?',(repo,)).fetchone()
        if not row:raise ValueError('Unknown project')
        return json.loads(row[0])
    def save(self,p):self.db.execute('INSERT OR REPLACE INTO projects VALUES(?,?)',(p['repo'],json.dumps(p)))
    def event(self,repo,kind,detail):self.db.execute('INSERT INTO history(repo,at,kind,detail) VALUES(?,?,?,?)',(repo,NOW(),kind,detail))
    def seed(self,p):
        with self.lock,self.db:
            if self.db.execute('SELECT 1 FROM projects WHERE repo=?',(p['repo'],)).fetchone():return
            p=dict(p);p['chats']={};p['sync']=None;p['sync_error']='';p['seen']=0
            for t in p['tasks']:t.update(source='curated GitHub snapshot / local interpretation',at=p['captured'])
            for r in p.pop('records',[]):self.db.execute('INSERT INTO records VALUES(?,?,?)',(p['repo'],r['key'],json.dumps(r,sort_keys=True)))
            self.save(p);self.event(p['repo'],'snapshot',p['source'])
    def list(self):
        with self.lock:return [dict(repo=x[0],name=json.loads(x[1])['name']) for x in self.db.execute('SELECT repo,data FROM projects')]
    def view(self,repo):
        with self.lock:
            p=self.get(repo);p['history']=[dict(x) for x in self.db.execute('SELECT * FROM history WHERE repo=? ORDER BY id DESC LIMIT 100',(repo,))];p['records']=[json.loads(x[0]) for x in self.db.execute('SELECT data FROM records WHERE repo=? ORDER BY key',(repo,))];p['unread']=self.db.execute('SELECT count(*) FROM history WHERE repo=? AND id>?',(repo,p['seen'])).fetchone()[0]
            for t in p['tasks']:t['eligible']=self.eligible(p,t);t['stale']=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(t['at'])).total_seconds()>86400
            return p
    @staticmethod
    def eligible(p,t):
        return t['state']=='ready' and (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(t['at'])).total_seconds()<=86400 and all(Engine.dep_met(p,d) for d in t['deps']) and not any(x['id']!=t['id'] and x['role']==t['role'] and x['state'] in {'submitted','working'} for x in p['tasks'])
    @staticmethod
    def dep_met(p,d):
        key,_,gate=d.partition('@'); chain=['delivered','validated','integrated','approval','accepted']; gate=gate or 'integrated'
        return gate in chain and any(x['id']==key and x['state'] in chain[chain.index(gate):] for x in p['tasks'])
    def action(self,repo,a):
        with self.lock,self.db:
            if a.get('op')=='create_project':
                if not REPO.fullmatch(repo) or self.db.execute('SELECT 1 FROM projects WHERE repo=?',(repo,)).fetchone():raise ValueError('Invalid or existing repository')
                roles=a.get('roles'); assert isinstance(roles,dict) and 1<=len(roles)<=30 and all(re.fullmatch('[a-z0-9_-]{1,24}',k) and isinstance(v,str) and 1<=len(v)<=60 for k,v in roles.items())
                p={'repo':repo,'name':repo,'roles':roles,'tasks':[],'chats':{},'sync':None,'sync_error':'','seen':0,'source':'local configuration','captured':NOW(),'build':'Unknown','rules':'Read repository contributor instructions.'};self.save(p);self.event(repo,'project','Created project');return
            p=self.get(repo);op=a['op']
            if op=='seen':p['seen']=self.db.execute('SELECT coalesce(max(id),0) FROM history WHERE repo=?',(repo,)).fetchone()[0]
            elif op=='chat':
                role=a['role'];url=a['url'];u=urllib.parse.urlparse(url)
                if role not in p['roles'] or (url and not(u.scheme=='https' and u.netloc=='chatgpt.com' and re.fullmatch(r'/(?:g/[^/]+/)?c/[^/]+/?',u.path) and not u.query and not u.fragment)):raise ValueError('Invalid conversation URL')
                p['chats'][role]=url;self.event(repo,'configuration','Conversation link updated for '+role)
            elif op=='import':
                n=a['issue'];role=a['role'];row=self.db.execute('SELECT data FROM records WHERE repo=? AND key=?',(repo,'issue:'+str(n))).fetchone()
                if not row or role not in p['roles'] or any(t['issue']==n for t in p['tasks']):raise ValueError('Unknown or already imported issue')
                r=json.loads(row[0]);m=re.match(r'\[([A-Z0-9-]+)\]',r['title']);id=m.group(1) if m else 'GH-'+str(n)
                if any(t['id']==id for t in p['tasks']):id='GH-'+str(n)
                p['tasks'].append(dict(id=id,role=role,title=r['title'],issue=n,state='unknown',deps=[],note='Imported repository issue; reconcile status and prerequisites before activation.',refs=[r['url']],at=NOW(),source='GitHub issue observed; ownership manually mapped'));self.event(repo,'import',id+' imported; no execution inference')
            elif op=='task':
                id=a['id'];role=a['role'];deps=a.get('deps',[])
                if not re.fullmatch('[A-Za-z0-9_-]{1,60}',id) or any(x['id']==id for x in p['tasks']) or role not in p['roles'] or not isinstance(deps,list) or any(not isinstance(d,str) or d.partition('@')[0] not in [x['id'] for x in p['tasks']] or (d.partition('@')[2] not in ('','delivered','validated','integrated','approval','accepted')) for d in deps):raise ValueError('Invalid task or dependencies')
                p['tasks'].append(dict(id=id,role=role,title=str(a['title'])[:300],issue=None,state='ready',deps=deps,note=str(a.get('note',''))[:2000],refs=[],at=NOW(),source='director local record'));self.event(repo,'task',id+' created')
            elif op=='refresh':
                t=next((x for x in p['tasks'] if x['id']==a['id']),None);note=str(a.get('note','')).strip()
                if not t or not note:raise ValueError('Evidence required')
                t.update(note=note[:2000],at=NOW(),source='director local record (not verified activity)');self.event(repo,'reconciled',t['id']+' | '+note[:500])
            elif op=='transition':
                t=next((x for x in p['tasks'] if x['id']==a['id']),None);s=a['state'];note=str(a.get('note','')).strip()
                if not t or s not in TRANS[t['state']] or not note:raise ValueError('Invalid transition or missing evidence note')
                if s=='submitted' and not self.eligible(p,t):raise ValueError('Dependencies or role capacity not satisfied')
                t.update(state=s,note=note[:2000],source='director local record (not verified activity)',at=NOW());self.event(repo,'transition',t['id']+' → '+s+' | '+note[:500])
            else:raise ValueError('Unknown action')
            self.save(p)
    def sync(self,repo,fetch):
        # Acquire complete bounded snapshot before replacing cached records; no network call under DB lock.
        phase='start';counts={};attempt=NOW()
        try:
            with self.lock,self.db:
                p=self.get(repo);p['sync_attempt']=attempt;p['sync_phase']='fetching';self.save(p)
            phase='issues';issues=fetch(repo,'issues?state=all&per_page=100');counts['issues_listed']=len(issues)
            # A successful but incomplete issue-list response must not silently erase known work orders.
            if getattr(fetch,'supports_issue_lookup',False):
                known={t['issue'] for t in p['tasks'] if type(t.get('issue')) is int and t['issue']>0}
                present={x.get('number') for x in issues if not x.get('pull_request')}
                missing=sorted(known-present);counts['missing_known_issues']=missing
                if len(missing)>20:raise ValueError('Known issue recovery cap; cached snapshot retained')
                for n in missing:
                    phase='issues/'+str(n);item=fetch(repo,phase)
                    if not isinstance(item,dict) or item.get('number')!=n or item.get('pull_request'):raise ValueError('Known issue lookup did not return exact issue '+str(n))
                    issues.append(item)
            counts['issues_total']=len(issues)
            phase='pulls';prs=fetch(repo,'pulls?state=all&per_page=100');counts['pulls']=len(prs)
            phase='actions/runs';runs=fetch(repo,'actions/runs?per_page=100');counts['runs']=len(runs)
            phase='comments';comments=fetch(repo,'issues/comments?per_page=100');counts['comments']=len(comments)
            phase='normalize';records=[]
            for kind,rows in [('issue',issues),('pr',prs),('ci',runs),('comment',comments)]:
                for x in rows:
                    if kind=='issue' and x.get('pull_request'):continue
                    k=kind+':'+str(x.get('number',x.get('id')));r={'key':k,'kind':kind,'title':x.get('title',x.get('name','Issue comment')),'url':x.get('html_url'),'state':x.get('conclusion') or x.get('state') or x.get('status'),'updated':x.get('updated_at'),'merged':x.get('merged_at'),'body':str(x.get('body') or '')[:12000], 'head_sha':x.get('head_sha') or (x.get('head') or {}).get('sha'), 'draft':x.get('draft'), 'base':(x.get('base') or {}).get('ref')}
                    if kind=='comment':
                        n=int(x['issue_url'].rsplit('/',1)[-1]);r['issue_number']=n;r['report']=parse_report(x.get('body'),repo,n)
                        if r['report'] and (r['report']['department'] not in p['roles'] or not any(t.get('work_order',t['id'])==r['report']['work_order'] and t['issue']==n and t['role']==r['report']['department'] for t in p['tasks'])):r['report']=None
                    records.append(r)
            with self.lock,self.db:
                p=self.get(repo);old={x[0]:x[1] for x in self.db.execute('SELECT key,data FROM records WHERE repo=?',(repo,))};self.db.execute('DELETE FROM records WHERE repo=?',(repo,));changes=0
                for r in records:
                    raw=json.dumps(r,sort_keys=True);self.db.execute('INSERT INTO records VALUES(?,?,?)',(repo,r['key'],raw));changes+=old.get(r['key'])!=raw
                changes+=len(set(old)-{r['key'] for r in records});p['sync']=NOW();p['sync_error']='';p['sync_phase']='complete';p['sync_diagnostics']={**counts,'records':len(records),'attempt':attempt};self.save(p)
                if changes:
                    for r in records:
                        if old.get(r['key'])!=json.dumps(r,sort_keys=True):self.event(repo,'repository observation',r['key']+' '+r['title']+' | '+str(r['state']))
                    for k in sorted(set(old)-{r['key'] for r in records}):self.event(repo,'record absent from snapshot',k)
                    self.event(repo,'sync',f'{len(records)} GitHub records; {changes} new/changed/removed. No automatic status promotion.')
        except Exception as e:
            with self.lock,self.db:
                p=self.get(repo);msg=(phase+': '+str(e))[:300];changed=p.get('sync_error')!=msg;p['sync_error']=msg;p['sync_phase']='failed';p['sync_diagnostics']={**counts,'failed_endpoint':phase,'attempt':attempt};self.save(p)
                if changed:self.event(repo,'sync failed',msg)
            raise
    def projection(self,repo):
        p=self.view(repo);out=[]
        for i,(role,name) in enumerate(p['roles'].items()):
            ts=[x for x in p['tasks'] if x['role']==role];t=next((x for x in ts if x['state']=='blocked'),None) or next((x for x in ts if x['state'] in {'submitted','working','approval','delivered'}),None) or (ts[-1] if ts else None)
            if role=='director':t=next((x for x in p['tasks'] if x['state']=='approval'),t)
            label=('stale record' if t and t['stale'] else t.get('dimensions',{}).get('assignment',t['state']) if t else 'unknown');detail=(t.get('work_order',t['id'])+' '+label) if t else 'No recorded activity'
            if t and not t['stale'] and t.get('dimensions',{}).get('readiness') in ('await_delivery','await_review','await_dependency','await_decision'):detail=t.get('work_order',t['id'])+' '+t['dimensions']['readiness'].replace('_',' ')
            # Native movement conveys only local work-order state. Submitted is never live work.
            state={'blocked':'error','working':'writing','delivered':'syncing','completed':'idle','validated':'researching','approval':'idle','integrated':'idle','accepted':'idle'}.get(label,'idle')
            safe=lambda s:''.join(c for c in s if c.isalnum() or c in ' -_')[:85]
            out.append(dict(agentId='role-'+role,name=safe(name),avatar='guest_role_'+str(((i-1)%6)+1),isMain=i==0,state=state,detail=detail,bubbleText=detail,authStatus='approved',source='monolith record',area='error' if state=='error' else 'breakroom' if state=='idle' else 'writing'))
        return out

def github(repo,path):
    import os
    if not REPO.fullmatch(repo):raise ValueError('Invalid repo')
    item=bool(re.fullmatch(r'issues/[1-9][0-9]*',path))
    rows=[]
    for page in range(1,11):
        headers={'Accept':'application/vnd.github+json','User-Agent':'Monolith-Studio-local','X-GitHub-Api-Version':'2022-11-28','Cache-Control':'no-cache'}
        if os.environ.get('MONOLITH_GITHUB_TOKEN'):headers['Authorization']='Bearer '+os.environ['MONOLITH_GITHUB_TOKEN']
        suffix='' if item else ('&' if '?' in path else '?')+'page='+str(page)
        req=urllib.request.Request('https://api.github.com/repos/'+repo+'/'+path+suffix,headers=headers)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req,timeout=15) as res:
                    data=json.load(res);more='rel="next"' in res.headers.get('Link','')
                break
            except urllib.error.HTTPError as exc:
                if attempt==2 or not 500<=exc.code<=599:raise
            except (urllib.error.URLError,TimeoutError):
                if attempt==2:raise
            time.sleep(2**attempt)
        if item:
            if not isinstance(data,dict):raise ValueError('Invalid issue response')
            return data
        batch=data.get('workflow_runs') if isinstance(data,dict) else data
        if not isinstance(batch,list) or not all(isinstance(x,dict) for x in batch):raise ValueError('Invalid GitHub collection response')
        rows.extend(batch)
        if not more:return rows
    raise ValueError('Pagination safety cap; previous snapshot retained')
github.supports_issue_lookup=True
