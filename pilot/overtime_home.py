"""Overtime read-only workspace: separate from the Monolith queue and storage."""
import json,re,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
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
def refresh(fetch=read_public):
    branch=json.loads(fetch('https://api.github.com/repos/'+PROJECT+'/branches/main'))
    sha=branch['commit']['sha']
    if not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{40}',sha): raise ValueError('Invalid commit')
    base='https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/'
    paths=['STATUS.md','PROJECT.md']+['roles/'+r+'.md' for r in ROLES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(lambda p:fetch(base+p),paths))
    if not all(isinstance(r,str) and 0<len(r)<=65536 for r in rows): raise ValueError('Invalid checkpoint')
    return dict(project=PROJECT,commit=sha,captured=datetime.now(timezone.utc).isoformat(),source='GitHub public main, pinned commit',status=rows[0],baseline=rows[1],roles=[dict(id=i,name=n,checkpoint=v) for i,n,v in zip(ROLES,NAMES,rows[2:])])
def read_route(path,query,method):
    if path not in ('/overtime','/api/overtime','/api/overtime/refresh'): return None
    # Fixed read-only workspace: hosting/navigation metadata cannot select a repository.
    # Explicit foreign/ambiguous project scopes remain denied.
    from urllib.parse import parse_qs
    try:
        scopes=parse_qs(query,keep_blank_values=True,max_num_fields=64).get('project',[])
    except (ValueError,TypeError):
        scopes=[None]
    if method!='GET' or (scopes and scopes!=[PROJECT]): return '403 Forbidden','application/json',b'{"error":"Invalid Overtime request"}'
    if path=='/overtime': return '200 OK','text/html; charset=utf-8',(ROOT/'overtime_home.html').read_bytes()
    try:
        obj=seed() if path=='/api/overtime' else refresh()
        return '200 OK','application/json',json.dumps(obj,ensure_ascii=False).encode()
    except Exception:
        return '503 Service Unavailable','application/json',b'{"error":"Repository refresh unavailable; retain last verified snapshot"}'
