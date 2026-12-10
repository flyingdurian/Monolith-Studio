"""Overtime read-only workspace: separate from the Monolith queue and storage."""
import json,re,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from overtime_assets import REGISTRY,registry_at,preview,HEX40,ID
ROOT=Path(__file__).resolve().parent
PROJECT='flyingdurian/Overtime-Restaurant'
ROLES=["lead-developer","art-director","technical-artist","gameplay-designer","ui-ux-designer","environment-equipment-artist","food-character-artist","audio-director","qa-simulation"]
NAMES=["Lead Developer","Art Director","Technical Artist","Gameplay Designer","UI/UX Designer","Environment & Equipment Artist","Food & Character Artist","Audio Director","QA & Simulation"]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('Unexpected redirect')
def read_public(url):
    req=urllib.request.Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'Monolith-Overtime-read-only'},method='GET')
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=4) as r:
        data=r.read(65537)
        if len(data)>65536: raise ValueError('Oversized checkpoint')
        return data.decode('utf-8')
def seed():
    return json.loads((ROOT/'overtime_seed.json').read_text(encoding='utf-8'))
def refresh(fetch=read_public,since=None):
    branch=json.loads(fetch('https://api.github.com/repos/'+PROJECT+'/branches/main'))
    sha=branch['commit']['sha']
    if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{40}',sha): raise ValueError('Invalid commit')
    if since==sha:return dict(project=PROJECT,commit=sha,unchanged=True,checked_at=datetime.now(timezone.utc).isoformat())
    base='https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/'
    paths=['STATUS.md','PROJECT.md']+['roles/'+r+'.md' for r in ROLES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(lambda p:fetch(base+p),paths))
    if not all(isinstance(r,str) and 0<len(r.encode('utf-8'))<=(524288 if p=='STATUS.md' else 65536) for p,r in zip(paths,rows)): raise ValueError('Invalid checkpoint')
    assets=registry_at(fetch,sha)
    return dict(assets=assets,project=PROJECT,commit=sha,captured=datetime.now(timezone.utc).isoformat(),source='GitHub main · authenticated pinned checkpoint',status=rows[0],baseline=rows[1],roles=[dict(id=i,name=n,checkpoint=v) for i,n,v in zip(ROLES,NAMES,rows[2:])])
def read_route(path,query,method,reader_factory=None,art=None):
    images={'/overtime-art/'+k+'.png' for k in ('base','art-director','gameplay-designer','audio-director','qa-simulation')}
    if path not in ('/overtime','/api/overtime','/api/overtime/refresh','/api/overtime/image') and path not in images:return None
    from urllib.parse import parse_qs
    try:
        q=parse_qs(query,keep_blank_values=True,max_num_fields=64);scopes=q.get('project',[]);since=q.get('since',[])
        valid_since=not since or (len(since)==1 and re.fullmatch('[0-9a-f]{40}',since[0]))
    except (ValueError,TypeError):
        scopes=[None];since=[];valid_since=False
    if method!='GET' or (scopes and scopes!=[PROJECT]) or not valid_since:return '403 Forbidden','application/json',b'{"error":"Invalid Overtime request"}'
    if path=='/api/overtime/image':
        try:
            sha,key,index=(q.get(k,[]) for k in ('commit','id','index'))
            if len(sha)!=1 or not HEX40.fullmatch(sha[0]) or len(key)!=1 or not ID.fullmatch(key[0]) or len(index)!=1 or not re.fullmatch(r'[0-9]{1,3}',index[0]):raise ValueError('Image selection')
            fetch=reader_factory() if reader_factory else None
            if not callable(fetch):raise ValueError('Private reader unavailable')
            mime,data=preview(fetch,sha[0],key[0],int(index[0]));return '200 OK',mime,data
        except Exception:return '404 Not Found','application/json',b'{"error":"Registered preview unavailable"}'
    if path=='/overtime':return '200 OK','text/html; charset=utf-8',(ROOT/'overtime_home.html').read_bytes()
    if path in images:
        key=path.removeprefix('/overtime-art/')
        data=art.get(key) if isinstance(art,dict) else art if key=='base.png' else None
        return ('200 OK','image/png',data) if data else ('404 Not Found','application/json',b'{"error":"Shared artwork unavailable"}')
    if path=='/api/overtime':
        obj=seed();obj['historical']=True;obj['source']='Historical onboarding snapshot; awaiting authenticated refresh'
        return '200 OK','application/json',json.dumps(obj,ensure_ascii=False).encode()
    try:
        fetch=reader_factory() if reader_factory else None
        if not callable(fetch):raise ValueError('Private reader unavailable')
        obj=refresh(fetch,since[0] if since else None)
        return '200 OK','application/json',json.dumps(obj,ensure_ascii=False).encode()
    except Exception:
        return '503 Service Unavailable','application/json',b'{"error":"Authenticated Overtime refresh unavailable; verify read-only GitHub access. Last snapshot retained."}'
