"""Monolith local server. Original office, no upstream runtime or dependencies."""
import argparse, os, json, secrets, webbrowser, errno, importlib.util
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from engine import Engine, github, TRANS
from checkpoint import Studio,upgrade
from original_checkpoint import apply_m12, seed_monolith
from polling import Poller
from coordination import CoordinationStudio,apply_reset
from scene_pack import ScenePack
from direction_c import apply_direction_c
from art_receipt import record_batch01
from art_decisions import apply_art_decisions,check_runtime_pack
from art_registry import Registry
from director_handoff import handoff_view,record_sent,apply_reported_dispatch,apply_capability_result,apply_followup_plan,apply_art_d_dispatch,apply_art_d_result,apply_visual_plan,apply_art_e_dispatch,apply_art_e_result,apply_layout_plan,apply_layout_dispatch,apply_qa_a_result,apply_art_f_result
from workflow_briefing import briefing,readiness_diagnostics
from studio_layout import requirements,validate_review_workstations
from atelier_preview import AtelierPreview, ART_G_LAYERS
from studio_directory import RoomCatalog,directory_view,scoped_layout
from master02 import Master02Review
from master02_placement import Placement02Review
from master03_review import Master03Review
from master03_stage import StageReview
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer
class ThreadedServer(ThreadingMixIn, WSGIServer):
    daemon_threads=True
ROOT=Path(__file__).resolve().parent; PORT=19001

def create_app(engine,office=None,fetch=github,poller=None,registry=None,offline=False,default_project=None,atelier=None,release_identity=None,room_catalogs=None,master02_review=None,director_sync=False,hosted_origin=None,request_nonce=None):
    if hosted_origin is not None:
        from urllib.parse import urlsplit
        u=urlsplit(hosted_origin)
        if not offline or not u.hostname or u.scheme!='https' or u.username or u.password or u.path or u.query or u.fragment or not request_nonce or len(request_nonce)<32:raise ValueError('Invalid protected hosted configuration')
    elif request_nonce is not None:raise ValueError('Stable request nonce requires hosted configuration')
    if director_sync and (not offline or not isinstance(master02_review,Master03Review) or release_identity is not None or atelier is not None):raise ValueError('Director sync requires explicit private Master03 local review')
    if master02_review and (not offline or release_identity is not None or atelier is not None):
        raise ValueError('Master 02 requires explicit standalone offline diagnostic')
    if master02_review:engine.get(master02_review.project)
    def visual_directory(directory):
        project_directory=getattr(master02_review,'project_directory',None)
        return project_directory(directory) if project_directory else directory
    if atelier and any(k in atelier.files for k in ART_G_LAYERS) and not offline:
        raise ValueError("ART-G comparison is offline review only")
    identity=dict(release_identity) if release_identity is not None else dict(mode='unidentified-local-runtime',source_revision=None,manifest_sha256=None)
    default_repo=default_project or engine.list()[0]['repo'];engine.get(default_repo);nonce=request_nonce or secrets.token_urlsafe(24)
    offices=office if isinstance(office,dict) else ({office.project:office} if office else {})
    for repo,pack in offices.items():
        check_runtime_pack(pack)
        if 'review_pose' in pack.public and (not offline or release_identity is not None or atelier is not None or repo!=pack.project):
            raise ValueError('Authored pose comparison requires explicit standalone offline diagnostic')
        if 'review_workstations' in pack.public:
            if not offline or release_identity is not None or atelier is not None or repo!=pack.project:
                raise ValueError('Integrated workstation layout is a separate explicit offline diagnostic only')
            validate_review_workstations(engine.get(repo),pack.public)
    catalogs=room_catalogs or {}
    if catalogs and (not offline or release_identity is not None or atelier is not None):
        raise ValueError('Authored room catalogs require explicit offline diagnostic')
    for repo,catalog in catalogs.items():
        if repo!=catalog.project or repo in offices:raise ValueError('Room catalog conflicts with project scene')
        catalog.program(engine.get(repo))
    allowed_hosts=(urlsplit(hosted_origin).netloc,) if hosted_origin else (f'localhost:{PORT}',f'127.0.0.1:{PORT}')
    allowed_origins=(hosted_origin,) if hosted_origin else (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}')
    def app(env,start):
        path=env.get('PATH_INFO','');method=env['REQUEST_METHOD'];host=env.get('HTTP_HOST','')
        def response(data,status='200 OK',mime='application/json'):
            if not isinstance(data,bytes):data=json.dumps(data).encode()
            start(status,[('Content-Type',mime),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer')]);return [data]
        if host not in allowed_hosts:return response({'error':'Invalid host'},'403 Forbidden')
        try:
            # Scope belongs to the request, never to mutable process-global selection.
            scopes=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True).get('project',[])
            if len(scopes)>1 or (scopes and not scopes[0]):raise ValueError('Exactly one project scope required')
            active=scopes[0] if scopes else default_repo
            if method=='POST':
                if not path.startswith('/api/') or env.get('HTTP_ORIGIN') not in allowed_origins or env.get('HTTP_X_MONOLITH_TOKEN')!=nonce:return response({'error':'Forbidden'},'403 Forbidden')
                n=int(env.get('CONTENT_LENGTH') or 0)
                if n<=0 or n>32000:raise ValueError('Invalid request size')
                a=json.loads(env['wsgi.input'].read(n));repo=a.get('repo',active)
                if path=='/api/select':
                    # Compatibility endpoint: validate and return; never change another tab.
                    if scopes and repo!=active:raise ValueError('Project scope mismatch')
                    return response(engine.view(repo))
                if repo!=active:raise ValueError('Project scope mismatch')
                if path=='/api/action':engine.action(repo,a)
                elif path=='/api/sync':
                    if offline and not director_sync:raise ValueError('Offline internal review: GitHub sync disabled')
                    if director_sync and not scopes:raise ValueError('Director sync requires explicit project scope')
                    with engine.lock:engine.get(repo)
                    if poller:
                        if not poller.run_once(repo,force=True):raise ValueError('GitHub rate limit cooldown; cached snapshot retained')
                    else:engine.sync(repo,fetch)
                elif path=='/api/director-handoff':
                    return response(record_sent(engine,repo,a.get('revision'),a.get('action')))
                else:return response({'error':'Not found'},'404 Not Found')
                return response(engine.view(active))
            if method!='GET':return response({'error':'Read only'},'405 Method Not Allowed')
            if path=='/':return response((ROOT/'index.html').read_bytes(),'200 OK','text/html; charset=utf-8')
            if path=='/assets/crew-atlas.png':return response((ROOT/'assets/crew-atlas.png').read_bytes(),'200 OK','image/png')
            if path in ('/scene-pack.js','/scene-motion.js','/studio_overview.js'):return response((ROOT/path[1:]).read_bytes(),'200 OK','application/javascript; charset=utf-8')
            if path.startswith('/atelier-assets/'):
                with engine.lock:project=engine.get(active)
                parts=path.split('/')
                content=atelier.asset(project,parts[2]) if atelier and len(parts)==3 else None
                return response(content,'200 OK','image/png') if content is not None else response({'error':'Not found'},'404 Not Found')
            if path.startswith('/master02-assets/'):
                parts=path.split('/')
                directory=None
                if master02_review and len(parts)==3 and scopes and active==master02_review.project and parts[2].startswith(('seated-','stage-')):
                    with engine.lock:directory,_=directory_view(engine.view(active),catalogs.get(active))
                    directory=visual_directory(directory)
                content=master02_review.asset(active,parts[2],directory) if master02_review and len(parts)==3 and scopes else None
                return response(content,'200 OK','image/png') if content is not None else response({'error':'Not found'},'404 Not Found')
            if path.startswith('/scene-assets/'): 
                scene=offices.get(active);parts=path.split('/')
                if len(parts)==4 and active in catalogs:scene=catalogs[active].by_scene.get(parts[2])
                if scene and len(parts)==4 and parts[2]==scene.public['id'] and parts[3] in scene.files:return response(scene.files[parts[3]],'200 OK','image/png')
                return response({'error':'Not found'},'404 Not Found')
            if path=='/office.js':return response((ROOT/'office.js').read_bytes(),'200 OK','application/javascript; charset=utf-8')
            if path in ('/api/art-registry','/api/director-handoff','/agents','/status'):
                with engine.lock:engine.get(active)
            if path=='/api/art-registry':return response(registry.view(active) if registry else {'project':active,'batches':[],'saved_review_selection':[],'events':[],'notice':'No local registry configured'})
            if path=='/api/director-handoff':return response(handoff_view(engine,active))
            if path=='/api/view':
                with engine.lock:
                    p=engine.view(active);h=handoff_view(engine,active);preview=atelier.view(p) if atelier else None
                    rooms=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True).get('room',[])
                    if len(rooms)>1 or (rooms and not rooms[0]):raise ValueError('Exactly one room scope required')
                    pack=offices.get(active);directory=None
                    if active in catalogs or pack is None:
                        directory,selected=directory_view(p,catalogs.get(active),rooms[0] if rooms else None)
                        if directory is not None:pack=selected
                    elif rooms:raise ValueError('Project has no room directory')
                    layout=scoped_layout(p,pack,directory) if directory else requirements(p,pack.public if pack else None,preview)
                    directory=visual_directory(directory)
                    return response(dict(offline=offline,repository_sync=bool(not offline or director_sync),release_identity=identity,atelier_preview=preview,studio_directory=directory,master02_review=master02_review.view(active,directory) if master02_review else None,studio_layout=layout,workflow_briefing=briefing(p,h,registry.list(p['repo']) if registry and h else None),director_handoff=h,readiness_diagnostics=readiness_diagnostics(p),project=p,projects=engine.list(),token=nonce,office=False,scene=pack.public if pack else None,visual="monolith-original-0.1",transitions={k:sorted(v) for k,v in TRANS.items()}))
            if path=='/agents':return response(engine.projection(active))
            if path=='/status':
                a=engine.projection(active);x=a[0] if a else {};return response(dict(state=x.get('state','idle'),detail='RECORDED: '+x.get('detail','Unknown'),officeName='Monolith Studio'))
            return response({'error':'Not found'},'404 Not Found')
        except Exception as e:return response({'error':str(e)[:400]},'400 Bad Request')
    return app

def bind_server():
    """Reserve the local port before any database migration, poller or browser open."""
    try:return make_server('127.0.0.1',PORT,None,server_class=ThreadedServer)
    except OSError as e:
        if e.errno in (errno.EADDRINUSE,10048) or getattr(e,'winerror',None)==10048:
            raise SystemExit(f'Monolith Studio could not start: local port {PORT} is already in use. If a review is already running, return to its terminal/browser; otherwise close the process using this port and try again. No second instance was started.') from None
        raise

def verified_release(args):
    """Only the explicit packaged launcher path may report a verified release.
    Recheck the local bundle before migrations; do not accept caller-supplied hashes.
    """
    if not getattr(args,'review_bundle',False):return None
    root=ROOT.parent
    if not args.offline or args.registered_review or args.art_store or getattr(args,'room_catalog',[]) or getattr(args,'master02_source',None) or getattr(args,'master02_slice',None) or getattr(args,'master02_layer01',None) or getattr(args,'master02_screens_r2',None) or getattr(args,'master02_seated',None) or getattr(args,'master02_seated_sha',None) or getattr(args,'master02_seated_support',None) or getattr(args,'master02_placement',None) or getattr(args,'master03_seated',None) or getattr(args,'master03_stage',None) or getattr(args,'director_sync',False) or [p.resolve() for p in args.scene_pack]!=[root/'headquarters']:
        raise ValueError('Verified review requires the packaged offline scene and no registry override')
    spec=importlib.util.spec_from_file_location('_monolith_review_verifier',root/'run_review.py')
    if spec is None or spec.loader is None:raise ValueError('Missing review verifier')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    m,identity=module.verified_identity(root)
    expected=root/'atelier' if m.get('atelier_preview') is True else None
    if (args.atelier_preview.resolve() if args.atelier_preview else None)!=expected or args.initial_project!=m['project'] or bool(getattr(args,'atelier_candidate',False))!=(m.get('atelier_candidate') is True):
        raise ValueError('Verified review configuration does not match manifest')
    return identity

def main():
    a=argparse.ArgumentParser();a.add_argument('--no-browser',action='store_true');a.add_argument('--data-dir',type=Path,default=ROOT/'local-data');a.add_argument('--scene-pack',type=Path,action='append',default=[],help='Validated local original artwork directory; repeat once per project');a.add_argument('--registered-review',action='store_true',help='Explicitly load saved, revalidated internal review selections');a.add_argument('--art-store',type=Path,help='Local verified art registry and intake directory');a.add_argument('--offline',action='store_true',help='Use only local records; disable manual and automatic network sync');a.add_argument('--initial-project',help='Project to open in browser');a.add_argument('--atelier-preview',type=Path,help='Optional exact ART-F diagnostic layers');a.add_argument('--atelier-candidate',action='store_true',help='Explicit offline ART-G two-layer comparison');a.add_argument('--review-bundle',action='store_true',help='Verify the enclosing private review package before startup');a.add_argument('--room-catalog',type=Path,action='append',default=[],help='Explicit offline authored medium/large room directory');a.add_argument('--master02-source',type=Path,help='Explicit private approved Master 02 PNG, offline only');a.add_argument('--master02-slice',type=Path,help='Optional independently validated lower-1 manifest');a.add_argument('--master02-layer01',type=Path,help='Exact independently verified ART-MASTER-LAYER-01 runtime directory');a.add_argument('--master02-screens-r2',type=Path,help='Exact verified neutral screen review, no chair');a.add_argument('--master02-seated',type=Path,help='Explicit combined seated state review manifest');a.add_argument('--master02-seated-sha',help='Exact manifest SHA256');a.add_argument('--master02-seated-support',type=Path,help='Exact lower-2 empty and screen support, no seated states');a.add_argument('--master02-placement',type=Path,help='Exact approved ART-PLACEMENT-02 archive; offline benchmark, no role binding');a.add_argument('--master03-seated',type=Path,help='Exact ART-MASTER-SEATED-03 archive; offline role-bound review');a.add_argument('--master03-stage',type=Path,help='Explicit independently reviewed stage ZIP');a.add_argument('--master03-stage-sha',help='Exact reviewed stage archive SHA256');a.add_argument('--director-sync',action='store_true',help='Allow manual read-only GitHub refresh in private Master03 review; requires local MONOLITH_GITHUB_TOKEN');args=a.parse_args()
    with bind_server() as srv:run_server(args,srv)

def run_server(args,srv):
    release=verified_release(args)
    master_source=getattr(args,'master02_source',None);master_slice=getattr(args,'master02_slice',None);master_layer01=getattr(args,'master02_layer01',None);master_screens=getattr(args,'master02_screens_r2',None);master_seated=getattr(args,'master02_seated',None);master_seated_sha=getattr(args,'master02_seated_sha',None);master_support=getattr(args,'master02_seated_support',None);placement=getattr(args,'master02_placement',None);master03=getattr(args,'master03_seated',None);stage=getattr(args,'master03_stage',None);stage_sha=getattr(args,'master03_stage_sha',None);director_sync=getattr(args,'director_sync',False)
    if bool(stage)!=bool(stage_sha) or (stage and not master03):raise ValueError('Stage requires exact SHA and Master03 base archive')
    if director_sync and (not args.offline or not master03 or not os.environ.get('MONOLITH_GITHUB_TOKEN')):raise ValueError('Director sync requires private Master03 review and local read-only GitHub token')
    if master03 and (placement or master_source or master_slice or master_layer01 or master_screens or master_seated or master_seated_sha or master_support):raise ValueError('Master03 cannot mix prior master assets')
    if placement and (master_source or master_slice or master_layer01 or master_screens or master_seated or master_seated_sha or master_support):raise ValueError('Placement baseline cannot mix prior master assets')
    if (master_slice or master_layer01 or master_screens or master_seated or master_seated_sha or master_support) and not master_source:raise ValueError('Master 02 slice requires approved source')
    if (master_source or placement or master03) and (not args.offline or release is not None or args.registered_review or args.atelier_preview):raise ValueError('Master 02 requires explicit standalone offline diagnostic')
    master_review=StageReview(master03,stage,stage_sha) if stage else Master03Review(master03) if master03 else Placement02Review(placement) if placement else Master02Review(master_source,master_slice,master_layer01,master_screens,master_seated,master_seated_sha,master_support) if master_source else None
    if args.atelier_candidate and (not args.offline or not args.atelier_preview):raise ValueError("ART-G comparison requires explicit offline atelier preview")
    atelier=AtelierPreview(args.atelier_preview, candidate=args.atelier_candidate) if args.atelier_preview else None
    catalogs={}
    if getattr(args,'room_catalog',[]):
        if not args.offline or release is not None or args.registered_review or atelier is not None:raise ValueError('Authored room catalogs require explicit offline diagnostic')
        for path in args.room_catalog:
            catalog=RoomCatalog(path)
            if catalog.project in catalogs:raise ValueError('Only one room catalog per project')
            catalogs[catalog.project]=catalog
    # Validate explicit scene files before creating local data. New integrated layout
    # review is never a verified release or automatic registry selection.
    explicit=[]
    for root in args.scene_pack:
        pack=ScenePack(root);check_runtime_pack(pack)
        if ('review_workstations' in pack.public or 'review_pose' in pack.public) and (not args.offline or release is not None or args.registered_review or atelier is not None):
            raise ValueError('Integrated workstation layout requires explicit standalone offline diagnostic')
        if pack.project in catalogs:raise ValueError('Room catalog conflicts with project scene')
        explicit.append(pack)
    data=args.data_dir;data.mkdir(parents=True,exist_ok=True);engine=CoordinationStudio(data/'studio.sqlite');seed=json.loads((ROOT/'seed.json').read_text())
    if not any(x['repo']==seed['repo'] for x in engine.list()):upgrade(engine,seed)
    apply_m12(engine);seed_monolith(engine);apply_reset(engine);apply_direction_c(engine);poller=Poller(engine,github);registry=Registry(args.art_store or data/'art-intake');packs=registry.resolve() if args.registered_review else {}
    if any('review_workstations' in pack.public or 'review_pose' in pack.public for pack in packs.values()):raise ValueError('Standalone layout or pose diagnostic cannot auto-select from registry')
    for pack in explicit:
        if pack.project in packs:raise ValueError('Only one active scene pack per project')
        packs[pack.project]=pack
    for pack in packs.values():
        if 'review_workstations' in pack.public:validate_review_workstations(engine.get(pack.project),pack.public)
        record_batch01(engine,pack)
    apply_art_decisions(engine)
    apply_reported_dispatch(engine)
    apply_capability_result(engine)
    apply_followup_plan(engine)
    apply_art_d_dispatch(engine)
    apply_art_d_result(engine)
    apply_visual_plan(engine)
    apply_art_e_dispatch(engine)
    apply_art_e_result(engine)
    apply_layout_plan(engine)
    apply_layout_dispatch(engine)
    apply_qa_a_result(engine)
    apply_art_f_result(engine)
    app=create_app(engine,office=packs,poller=poller,registry=registry,offline=args.offline,default_project=args.initial_project,atelier=atelier,release_identity=release,room_catalogs=catalogs,master02_review=master_review,director_sync=director_sync)
    srv.set_app(app)
    if not args.offline:poller.start()
    url=f'http://127.0.0.1:{PORT}'
    if args.initial_project:
        from urllib.parse import urlencode
        engine.get(args.initial_project);url+='/?'+urlencode({'project':args.initial_project,**({'view':'management'} if master_review and args.initial_project==master_review.project else {})})
    print('Monolith Studio — '+url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        poller.stop.set()
        if args.offline:engine.db.close()
if __name__=='__main__':main()
