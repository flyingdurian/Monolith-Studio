"""Overtime read-only workspace: separate from the Monolith queue and storage."""
import json,re,urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from overtime_assets import REGISTRY,registry_at,preview,HEX40,ID,merge_captured,captured_receipts,eligible_rows,CACHE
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
    obj=json.loads((ROOT/'overtime_seed.json').read_text(encoding='utf-8'))
    if 'assets' in obj or 'library_receipts' in obj:
        obj['assets']=eligible_rows(obj.get('assets',[]));obj['library_receipts']=captured_receipts(obj['assets'],obj)
    return obj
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
    snapshot=seed();assets=merge_captured(registry_at(fetch,sha),snapshot)
    receipts=captured_receipts(assets,snapshot)
    return dict(assets=assets,library_receipts=receipts,project=PROJECT,commit=sha,captured=datetime.now(timezone.utc).isoformat(),source='GitHub main · authenticated pinned checkpoint',status=rows[0],baseline=rows[1],roles=[dict(id=i,name=n,checkpoint=v) for i,n,v in zip(ROLES,NAMES,rows[2:])])
# Positive byte authorization for the exact existing Master03 and four stage-native actors.
# Adding a new role requires separate source/identity/state-set review and Director decision.
STAGE_PINS={
 'base.png':'920be6454fd5b2006fb2c3d0382a785c40b8e9eb55194f3bb88ddadc6a2b910f',
 'art-director.png':'b1f13845889a7711a4fac52fbc61149759d184adb8302e36249f9ebf7c4e0b34',
 'gameplay-designer.png':'b35a6cbd38314437894a6d6424da5a9a6b5dfea052b84d9a9bddf670822b4705',
 'audio-director.png':'4b68aca08e3ba098166da59e10d8ea5dbe5beb08a1733d4e7cdfb5f4ead9b60c',
 'qa-simulation.png':'f1f4df96db4ce1653c07d144ab75742d492b3811c3eb1eacdfb1f16cde007644'}
def stage_asset(key,art):
    import hashlib
    if key not in STAGE_PINS:return None
    base=art.get('base.png') if isinstance(art,dict) else art
    if not isinstance(base,bytes) or hashlib.sha256(base).hexdigest()!=STAGE_PINS['base.png']:return None
    data=base if key=='base.png' else art.get(key) if isinstance(art,dict) else None
    if not isinstance(data,bytes) or hashlib.sha256(data).hexdigest()!=STAGE_PINS[key]:return None
    return data
MOTION_PINS={
 'lead-developer.png':'584d14450add417a4240890afa7bd5f751247e2ed6ff19093bd80de353d3d506',
 'creative-director.png':'d11c7e6538c60bb6a827e15c5aa0f22c2996386d532e5a68c82d675a13f06cfa',
 'lead-developer-ambient.png':'ea64c5a5bc832406f31852050191866d8be185ecd85e0074c63e61e2e67465a1',
 'art-director-ambient.png':'2beb1c3306b43156ed2d4238d25342c068f74e0bb7727b267cc076432d48e260',
 'creative-director-ambient.png':'fadbba827711b2089d42ffd3b7fd384570f22893fd5f8d33e03d498335a19805'}
# Creative Director approved exact MOTION-04 ambient and MOTION-05 manual gestures.
MOTION_ROLES={'audio-director-ambient.png':'audio-director','gameplay-designer-ambient.png':'gameplay-designer','qa-simulation-ambient.png':'qa-simulation','art-director-ambient.png':'art-director','lead-developer-ambient.png':'lead-developer','creative-director-ambient.png':'creative-director','gesture-art-consider.png':'art-director','gesture-art-explain-transition.png':'art-director','gesture-audio-acknowledge.png':'audio-director','gesture-director-posture-reset.png':'creative-director','gesture-gameplay-explain.png':'gameplay-designer','gesture-lead-shoulder-reset.png':'lead-developer','gesture-qa-acknowledge.png':'qa-simulation'}
MOTION_PINS.update({'audio-director-ambient.png':'e4012c29618a67828b8409f9e3a16039f846b7e4cf67b9c57a52682c93a95cab','gameplay-designer-ambient.png':'5896ab8bbbf68a5b32940d0eda8c257a8fa843c298d03266cc6dde41bab7c029','qa-simulation-ambient.png':'80c53c5ac79cda816736e9e20916b4e1b886212335d11489e1f43f4e89792bfb','gesture-art-consider.png':'fd715f8026a0ccfefbbb06397d809436190c2b033f1d2cfe9b04925230dadaed','gesture-art-explain-transition.png':'63bff8c3f879067bd25f1210ebf568f5cf3239dde6207e7f87f56bb92a93c20d','gesture-audio-acknowledge.png':'c9882919175dec08cf3e4abf81a202f868fc082f967a66d8505b9988e292e972','gesture-director-posture-reset.png':'15238ebb1c858708e736d4c7a55f27e56aeda520ce4150b92f76ca5131cc80c2','gesture-gameplay-explain.png':'3915028a3b2aca8345156bf3bdd7167132a7d8d058cf8e6c9d492187bb2ce81f','gesture-lead-shoulder-reset.png':'4ce6f5f94cc413cd91cf5db6dbe0d555ddff8acd45ab896a9136877ed86fbc68','gesture-qa-acknowledge.png':'91b09fe1683dd0a3180e45953a8ea9190c16ee606320def4576b70050f640b95'})
def motion_asset(key,art,cache=CACHE):
    """Private review candidates, only over the identical master and original Art neutral."""
    import hashlib
    if key not in MOTION_PINS or not isinstance(art,dict) or stage_asset('base.png',art) is None:return None
    role=MOTION_ROLES.get(key)
    if role:
        neutral=role+'.png'
        if neutral in STAGE_PINS:
            if stage_asset(neutral,art) is None:return None
        elif motion_asset(neutral,art,cache) is None:return None
    try:
        with (cache/MOTION_PINS[key]).open('rb') as f:data=f.read(131073)
    except OSError:return None
    if len(data)>131072 or not data.startswith(b'\x89PNG\r\n\x1a\n') or hashlib.sha256(data).hexdigest()!=MOTION_PINS[key]:return None
    return data
def read_route(path,query,method,reader_factory=None,art=None):
    images={'/overtime-art/'+k for k in (*STAGE_PINS,*MOTION_PINS)}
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
            mime,data=preview(fetch,sha[0],key[0],int(index[0]),snapshot=seed());return '200 OK',mime,data
        except Exception:return '404 Not Found','application/json',b'{"error":"Registered preview unavailable"}'
    if path=='/overtime':return '200 OK','text/html; charset=utf-8',(ROOT/'overtime_home.html').read_bytes()
    if path in images:
        key=path.removeprefix('/overtime-art/')
        data=motion_asset(key,art) if key in MOTION_PINS else stage_asset(key,art)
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
