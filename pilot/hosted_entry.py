"""Private WEB-TEST-02 application factory. No network or credentials at import."""
import json,os,hashlib,time,urllib.request,urllib.error
from pathlib import Path
from hosted_runtime import HostedApplication,ScopedGitHub,postgres_store
from launch import create_app,ROOT
from checkpoint import upgrade
from original_checkpoint import apply_m12,seed_monolith,MONOLITH,PILOT
from coordination import apply_reset
from direction_c import apply_direction_c
from scene_pack import ScenePack
from studio_directory import RoomCatalog
from master03_stage import StageReview
from art_receipt import record_batch01
from art_decisions import apply_art_decisions
from director_handoff import (apply_reported_dispatch,apply_capability_result,apply_followup_plan,
    apply_art_d_dispatch,apply_art_d_result,apply_visual_plan,apply_art_e_dispatch,apply_art_e_result,
    apply_layout_plan,apply_layout_dispatch,apply_qa_a_result,apply_art_f_result)

PRIOR_LEDGER='1191b1555291f813d9d4ba1eb440c51fcf0eac2cc4038708e3dde02da6052798'
STAGE_PIN='fa6f2e9bd52ef0129327079de7def935738869e047b6663453e9abd67cbe98bc'
REPOS=(PILOT,MONOLITH)

def pinned_runtime(root):
    """Read only runtime art files listed in the exact prior review ledger."""
    root=Path(root).resolve();raw=(root/'bundle.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PRIOR_LEDGER:raise ValueError('Prior private runtime ledger mismatch')
    ledger=json.loads(raw)['files']
    required=[k for k in ledger if k.startswith(('catalog/','headquarters/'))]
    required+=['art-source/ART-MASTER-SEATED-03.zip','art-source/ART-STAGE-01-runtime.zip']
    for name in required:
        path=(root/name).resolve()
        if root not in path.parents:raise ValueError('Private asset path escape')
        data=path.read_bytes()
        if ledger[name]!={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}:raise ValueError('Private runtime asset mismatch')
    seed_bytes=(ROOT/'seed.json').read_bytes()
    if ledger['pilot/seed.json']!={'bytes':len(seed_bytes),'sha256':hashlib.sha256(seed_bytes).hexdigest()}:raise ValueError('Seed pin mismatch')
    return (StageReview(root/'art-source/ART-MASTER-SEATED-03.zip',root/'art-source/ART-STAGE-01-runtime.zip',STAGE_PIN),
            ScenePack(root/'headquarters'),RoomCatalog(root/'catalog/rooms.json'),json.loads(seed_bytes))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('Unexpected GitHub redirect')

class ReadOnlyGitHub:
    """One bounded refresh session; fixed API host, no credential forwarding."""
    supports_issue_lookup=True
    def __init__(self,token):
        if not token or any(c.isspace() for c in token):raise ValueError('Read-only GitHub credential required')
        self.token=token;self.deadline=time.monotonic()+40
        self.opener=urllib.request.build_opener(NoRedirect())
    def __call__(self,repo,path):
        import re
        if repo not in REPOS or not (path in ScopedGitHub.PATHS or re.fullmatch(r'issues/[1-9][0-9]*',path)):raise ValueError('Unapproved GitHub read')
        single='?' not in path;rows=[]
        for page in range(1,11):
            remaining=self.deadline-time.monotonic()
            if remaining<=0:raise ValueError('Refresh time budget exhausted; cached snapshot retained')
            url='https://api.github.com/repos/'+repo+'/'+path+('' if single else '&page='+str(page))
            request=urllib.request.Request(url,headers={'Authorization':'Bearer '+self.token,'Accept':'application/vnd.github+json','User-Agent':'Monolith-Studio-private-test','X-GitHub-Api-Version':'2022-11-28'},method='GET')
            with self.opener.open(request,timeout=min(8,remaining)) as response:
                data=response.read(8*1024*1024+1)
                if len(data)>8*1024*1024:raise ValueError('GitHub page size limit')
                item=json.loads(data);more='rel="next"' in response.headers.get('Link','')
            if single:
                if not isinstance(item,dict):raise ValueError('Unexpected issue response')
                return item
            batch=item.get('workflow_runs') if isinstance(item,dict) else item
            if not isinstance(batch,list) or not all(isinstance(v,dict) for v in batch):raise ValueError('Unexpected collection')
            rows.extend(batch)
            if not more:return rows
        raise ValueError('Pagination limit; cached snapshot retained')

    def overtime_read(self,url):
        """Dedicated private Overtime read capability; no general scope expansion."""
        from overtime_home import PROJECT,ROLES
        from overtime_assets import REGISTRY,MAX_IMAGE
        import base64,re
        branch='https://api.github.com/repos/'+PROJECT+'/branches/main'
        paths={'STATUS.md','PROJECT.md',REGISTRY}|{'roles/'+r+'.md' for r in ROLES}
        raw=re.fullmatch(r'https://raw\.githubusercontent\.com/'+re.escape(PROJECT)+r'/([0-9a-f]{40})/studio/(.+)',url)
        blob=re.fullmatch(r'https://api\.github\.com/repos/'+re.escape(PROJECT)+r'/git/blobs/([0-9a-f]{40})',url)
        if url==branch: target=branch
        elif raw and raw[2] in paths: target='https://api.github.com/repos/'+PROJECT+'/contents/studio/'+raw[2]+'?ref='+raw[1]
        elif blob: target=url
        else: raise ValueError('Overtime read outside fixed scope')
        remaining=self.deadline-time.monotonic()
        if remaining<=0:raise ValueError('Overtime refresh deadline')
        request=urllib.request.Request(target,headers={'Authorization':'Bearer '+self.token,'Accept':'application/vnd.github+json','User-Agent':'Monolith-Studio-private-test','X-GitHub-Api-Version':'2022-11-28'},method='GET')
        with self.opener.open(request,timeout=min(5,remaining)) as response:
            limit=MAX_IMAGE if blob else (524288 if raw and raw[2] in ('STATUS.md',REGISTRY) else 65536)
            budget=limit*2+32768
            data=response.read(budget+1)
            if len(data)>budget:raise ValueError('Overtime response too large')
        if url==branch:return data.decode('utf-8')
        obj=json.loads(data)
        if obj.get('encoding')!='base64' or (not blob and obj.get('type')!='file') or (blob and obj.get('sha')!=blob[1]):raise ValueError('Expected pinned file')
        content=base64.b64decode(''.join(obj['content'].split()),validate=True)
        if not 0<len(content)<=limit:raise ValueError('Checkpoint size')
        return content if blob else content.decode('utf-8')

# Shared visual role avatars, not game art or evidence of actual specialist activity.
# Only the exact neutral assets from the existing immutable stage are mounted.
OVERTIME_AVATARS={'art-director':('lower-2','art',[455,573,260,151],[35,28,180,123]),
                 'gameplay-designer':('upper-2','gameplay',[455,267,260,170],[35,28,195,142]),
                 'audio-director':('lower-3','audio',[736,573,258,151],[35,28,193,123]),
                 'qa-simulation':('lower-5','qa',[1295,573,270,151],[35,28,205,123])}
def overtime_artwork(review):
    result={'base.png':review.files['approved-base']}
    stage=review.public['stage']['bays']
    for role,(bay,source_role,rect,insert) in OVERTIME_AVATARS.items():
        row=stage[bay]
        if row['role']!=source_role or row['rect']!=rect or row['insert']!=insert or not row['character']:raise ValueError('Shared role avatar binding mismatch')
        neutral=row['states']['neutral']
        expected='stage-'+bay+'-state-neutral'
        if neutral['asset']!=expected or neutral['size']!=insert[2:]:raise ValueError('Shared role avatar asset mismatch')
        data=review.files[expected]
        if hashlib.sha256(data).hexdigest()!=neutral['sha256']:raise ValueError('Shared role avatar integrity')
        result[role+'.png']=data
    return result

def create_hosted(private_root,origin,secret,store,fetch_factory=None,*,life_review_root=None):
    review,hq,catalog,seed_data=pinned_runtime(private_root)
    # Explicit local review mount only. Existing deployment factory stays disabled.
    life=None
    if life_review_root is not None:
        from life_review import LifeReview
        life=LifeReview(life_review_root)
    def seed(e):
        upgrade(e,seed_data);apply_m12(e);seed_monolith(e);apply_reset(e);apply_direction_c(e);record_batch01(e,hq)
        for fn in (apply_art_decisions,apply_reported_dispatch,apply_capability_result,apply_followup_plan,
                   apply_art_d_dispatch,apply_art_d_result,apply_visual_plan,apply_art_e_dispatch,apply_art_e_result,
                   apply_layout_plan,apply_layout_dispatch,apply_qa_a_result,apply_art_f_result):fn(e)
    def build(e,o,n):
        fetch=ScopedGitHub(REPOS,fetch_factory()) if fetch_factory else None
        from studio_home import wrap
        app=create_app(e,office={hq.project:hq},offline=True,default_project=MONOLITH,room_catalogs={catalog.project:catalog},
            master02_review=review,director_sync=fetch is not None,hosted_origin=o,request_nonce=n,**({'fetch':fetch} if fetch else {}))
        return wrap(app,e,review,n,fetch,hq=hq)
    return HostedApplication(origin,secret,REPOS,store,seed,build,overtime_reader=(lambda:getattr(fetch_factory(),'overtime_read',None)) if fetch_factory else None,overtime_art=overtime_artwork(review),life_review=life)

def application_from_env():
    """Fail closed if any required deployment binding is missing."""
    keys=('MONOLITH_PRIVATE_ROOT','MONOLITH_HOSTED_ORIGIN','MONOLITH_OWNER_SECRET','MONOLITH_DATABASE_URL','MONOLITH_GITHUB_TOKEN')
    if any(not os.environ.get(k) for k in keys):raise ValueError('Hosted configuration incomplete')
    token=os.environ['MONOLITH_GITHUB_TOKEN']
    return create_hosted(os.environ['MONOLITH_PRIVATE_ROOT'],os.environ['MONOLITH_HOSTED_ORIGIN'],os.environ['MONOLITH_OWNER_SECRET'],
        postgres_store(os.environ['MONOLITH_DATABASE_URL']),lambda:ReadOnlyGitHub(token))
