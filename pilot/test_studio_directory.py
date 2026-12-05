"""Scope/identity/manifest tests for the actual room directory, synthetic art only."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from urllib.parse import urlencode
from studio_directory import RoomCatalog,directory_view,planned,roles_for
from launch import create_app
from direction_c import apply_direction_c
from test_scene import png
from test_reset import MONOLITH,PILOT
import test_reset
import test_session_scope


def write_room(root,project,room,role=None,actor=True):
    folder=root/room;folder.mkdir(parents=True,exist_ok=True)
    assets=[]
    def asset(id,w,h,color):
        raw=png(w,h,lambda x,y:color);(folder/(id+'.png')).write_bytes(raw)
        assets.append(dict(id=id,path=id+'.png',size=[w,h],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='test only',provenance='synthetic fixture, not artwork'))
    shade={'floor-1-hub':b'\x21\x46\x68\xff','office-1':b'\x88\x44\x22\xff','floor-2-hub':b'\x47\x68\x21\xff','office-6':b'\x66\x45\x85\xff'}.get(room,b'\x44\x66\x77\xff')
    asset('base',320,320,shade)
    actors=[]
    if role and actor:
        asset('crew',32,48,b'\x11\xa8\xc0\xff')
        actors=[dict(id=role+'-fixture',role=role,name='Technical fixture',position=[190,220],anchor=[16,48],scale=1,z=100,clips={'idle':dict(asset='crew',loop=False,frames=[dict(rect=[0,0,32,48],ms=1000)])})]
    scene=dict(version='1.1',id='room-'+room,project=project,size=[320,320],assets=assets,layers=[dict(asset='base',rect=[0,0,320,320],z=0)],actors=actors,hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]},review_mode='static-internal')
    if role:scene['review_workstations']=[dict(role=role,rect=[135,125,110,115])]
    raw=json.dumps(scene).encode();(folder/'scene.json').write_bytes(raw)
    return dict(directory=room,scene_sha256=hashlib.sha256(raw).hexdigest(),portals=[])


def catalog_fixture(root,project):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);plan=planned(project)
    entries={}
    for ident in ('floor-1-hub','office-1','floor-2-hub','office-6'):
        room=next(r for r in plan['rooms'] if r['id']==ident);roles=roles_for(plan,room)
        entries[ident]=write_room(root,project['repo'],ident,roles[0] if roles else None,actor=ident!='office-6')
    # Paired entrance artwork regions: no fake door to pending office.
    entries['floor-1-hub']['portals']=[dict(to='office-1',rect=[20,30,50,60])]
    entries['office-1']['portals']=[dict(to='floor-1-hub',rect=[20,30,50,60])]
    m=dict(version='1.0',project=project['repo'],capacity=plan['agent_capacity'],slot_roles=[s['role'] for s in plan['agent_slots']],rooms=entries)
    path=root/'rooms.json';path.write_text(json.dumps(m));return path

class Directory(unittest.TestCase):
    def setUp(self):
        self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e;apply_direction_c(self.e);self.project=self.e.get(PILOT)
        self.path=catalog_fixture(Path(self.t.tmp.name)/'rooms',self.project);self.catalog=RoomCatalog(self.path)
    def tearDown(self):self.t.tearDown()
    req=test_session_scope.Scope.req
    def read(self,room=None,repo=PILOT):
        return self.req('/api/view',query=urlencode({'project':repo,**({'room':room} if room is not None else {})}))
    def mutate_manifest(self,fn):
        m=json.loads(self.path.read_text());fn(m);self.path.write_text(json.dumps(m))
    def mutate_scene(self,ident,fn):
        folder=self.path.parent/ident;path=folder/'scene.json';m=json.loads(path.read_text());fn(m);raw=json.dumps(m).encode();path.write_bytes(raw)
        self.mutate_manifest(lambda m:m['rooms'][ident].update(scene_sha256=hashlib.sha256(raw).hexdigest()))
    def test_planned_scope_and_vacancies(self):
        self.app=create_app(self.e,offline=True,default_project=PILOT)
        before=copy.deepcopy(self.project);v=self.read()[1];d=v['studio_directory'];self.assertEqual(d['current'],'floor-1-hub');self.assertEqual(d['agent_capacity'],10);self.assertEqual(d['configured_agents'],7);self.assertEqual(d['vacant_capacity'],3);self.assertEqual(d['artwork_rooms'],0);self.assertIsNone(v['scene'])
        a=self.read('office-1')[1];self.assertEqual(a['studio_directory']['current'],'office-1');self.assertEqual(next(r for r in a['studio_directory']['rooms'] if r['id']=='office-1')['roles'],['lead']);self.assertIsNone(a['scene'])
        b=self.read('office-10')[1];self.assertEqual(next(r for r in b['studio_directory']['rooms'] if r['id']=='office-10')['roles'],[]);self.assertIsNone(b['scene'])
        self.assertIsNone(self.read(repo=MONOLITH)[1]['studio_directory']);self.assertEqual(self.read('office-1',MONOLITH)[0],400);self.assertEqual(self.read('office-99')[0],400);self.assertEqual(self.read('')[0],400);self.assertEqual(self.req('/api/view',query='project='+PILOT+'&room=office-1&room=office-2')[0],400);self.assertEqual(self.e.get(PILOT),before)
    def test_actual_room_selection_and_assets_scoped(self):
        self.app=create_app(self.e,offline=True,default_project=PILOT,room_catalogs={PILOT:self.catalog})
        before=[self.e.get(r) for r in (PILOT,MONOLITH)]
        initial=self.read()[1];self.assertEqual(initial['scene']['id'],'room-floor-1-hub');self.assertEqual(initial['studio_directory']['artwork_rooms'],4);self.assertEqual(initial['studio_directory']['portals'],[{'to':'office-1','rect':[20,30,50,60]}]);self.assertEqual(initial['studio_layout']['workstation_evidence'],{})
        v=self.read('office-1')[1];self.assertEqual(v['scene']['id'],'room-office-1');self.assertEqual(v['studio_layout']['workstation_evidence'],{'lead':'integrated-workstation-review'});self.assertEqual(v['studio_layout']['configured_workstations'],8);self.assertEqual(v['studio_layout']['illustrated_roles'],['lead'])
        self.assertEqual(self.read('office-6')[1]['scene']['id'],'room-office-6');self.assertIsNone(self.read('office-10')[1]['scene']);self.assertEqual(self.read()[1]['scene']['id'],initial['scene']['id'])
        for ident,pack in self.catalog.packs.items():
            for key,raw in pack.files.items():
                path='/scene-assets/'+pack.public['id']+'/'+key
                self.assertEqual(self.req(path,PILOT),(200,raw));self.assertEqual(self.req(path,MONOLITH)[0],404)
        self.assertEqual([self.e.get(r) for r in (PILOT,MONOLITH)],before)
    def test_explicit_offline_only(self):
        for kw in ({},{'offline':True,'release_identity':{'mode':'verified'}},{'offline':True,'room_catalogs':{MONOLITH:self.catalog}}):
            with self.assertRaises(ValueError):create_app(self.e,**({'room_catalogs':{PILOT:self.catalog},**kw}))
    def test_manifest_pins_and_paths(self):
        original=self.path.read_bytes()
        for entry in ({'directory':'../outside'},{'scene_sha256':'0'*64}):
            self.path.write_bytes(original);self.mutate_manifest(lambda m:m['rooms']['office-1'].update(entry))
            with self.assertRaises(ValueError):RoomCatalog(self.path)
    def test_role_ledger_reordering_rejected(self):
        self.mutate_manifest(lambda m:m['slot_roles'].reverse());c=RoomCatalog(self.path)
        with self.assertRaises(ValueError):c.program(self.project)
    def test_wrong_room_role_and_missing_desk_rejected(self):
        self.mutate_scene('office-1',lambda s:(s.update(actors=[]),s.pop('review_workstations')))
        with self.assertRaisesRegex(ValueError,'exact assigned workstation'):RoomCatalog(self.path).program(self.project)
        self.mutate_scene('office-1',lambda s:s.update(review_workstations=[dict(role='director',rect=[130,130,50,50])]))
        with self.assertRaisesRegex(ValueError,'another room'):RoomCatalog(self.path).program(self.project)
    def test_duplicate_scene_id_and_actor_rejected(self):
        self.mutate_scene('office-6',lambda s:s.update(id='room-office-1'))
        with self.assertRaisesRegex(ValueError,'duplicate scene'):RoomCatalog(self.path)
    def test_duplicate_actor_id_even_different_role_rejected(self):
        r=roles_for(planned(self.project),next(x for x in planned(self.project)['rooms'] if x['id']=='office-6'))[0]
        entry=write_room(self.path.parent,PILOT,'office-6',r,actor=True)
        self.mutate_manifest(lambda m:m['rooms'].update({'office-6':entry}))
        self.mutate_scene('office-6',lambda s:s['actors'][0].update(id='lead-fixture'))
        with self.assertRaisesRegex(ValueError,'duplicate actor/role'):RoomCatalog(self.path)
    def test_incomplete_background_and_nonstatic_rejected(self):
        self.mutate_scene('floor-1-hub',lambda s:s['layers'][0].update(rect=[0,0,160,320]))
        with self.assertRaisesRegex(ValueError,'complete native'):RoomCatalog(self.path)
    def test_portals_require_reciprocal_actual_link_and_native_bounds(self):
        original=self.path.read_bytes()
        for change in ([dict(to='office-2',rect=[20,30,50,60])],[dict(to='office-1',rect=[300,300,40,40])],[]):
            self.path.write_bytes(original);self.mutate_manifest(lambda m:m['rooms']['floor-1-hub'].update(portals=change))
            with self.assertRaises(ValueError):RoomCatalog(self.path).program(self.project)
        self.path.write_bytes(original);self.mutate_manifest(lambda m:m['rooms']['office-1']['portals'][0].update(rect=[150,150,50,50]))
        with self.assertRaisesRegex(ValueError,'overlaps'):RoomCatalog(self.path)
    def test_monolith_catalog_cannot_replace_original(self):
        self.mutate_manifest(lambda m:m.update(project=MONOLITH))
        with self.assertRaisesRegex(ValueError,'not replaceable'):RoomCatalog(self.path)

if __name__=='__main__':unittest.main()
