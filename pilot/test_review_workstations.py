"""Synthetic, rearranged three-workstation scene; not artwork or creative acceptance."""
import copy, hashlib, json, tempfile, unittest
from pathlib import Path
from test_scene import fixture, png
from scene_pack import ScenePack
from studio_layout import requirements
from launch import create_app
from direction_c import apply_direction_c
import test_reset
from test_reset import MONOLITH, PILOT
import test_session_scope


def layout_fixture(root):
    root=Path(root);m=fixture(root)
    data=png(1920,1080);(root/'base.png').write_bytes(data)
    m['assets'][0].update(size=[1920,1080],sha256=hashlib.sha256(data).hexdigest())
    m['layers']=[dict(asset='base',rect=[0,0,1920,1080],z=0)]
    m.update(version='1.1',id='rearranged-synthetic-layout',size=[1920,1080],review_mode='static-internal',hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]},review_workstations=[dict(role='director',rect=[1300,180,320,150]),dict(role='lead',rect=[120,350,270,180]),dict(role='pixel-art',rect=[1380,800,320,160])])
    a=m['actors'][0];a.update(id='creative-director',position=[1500,490]);a['clips']['idle']['frames']=a['clips']['idle']['frames'][:1];a['clips']['idle']['loop']=False
    m['actors'].append({**copy.deepcopy(a),'id':'lead-developer','role':'lead','position':[260,690]})
    c={**copy.deepcopy(a),'id':'kapi','name':'Companion fixture','position':[900,620],'scale':.75};c.pop('role');m['actors'].append(c)
    (root/'scene.json').write_text(json.dumps(m));return m


class Workstations(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=layout_fixture(self.root)
    def tearDown(self):self.tmp.cleanup()
    def pack(self):
        (self.root/'scene.json').write_text(json.dumps(self.m));return ScenePack(self.root)
    def test_rearranged_scene_all_roles_no_art_actor(self):
        p=self.pack();self.assertEqual(p.public['size'],[1920,1080]);self.assertEqual(len(p.public['review_workstations']),3);self.assertNotIn('pixel-art',{a.get('role') for a in p.public['actors']});self.assertEqual(p.public['hotspots'],[]);self.assertEqual(p.public['navigation']['nodes'],[])
    def test_invalid_schema_and_bounds(self):
        for change in ({'role':'director'},{'rect':[1910,900,20,20]},{'rect':[1310,190,100,100]},{'actor':'fake'}):
            with self.subTest(change=change):
                old=copy.deepcopy(self.m);self.m['review_workstations'][2].update(change)
                with self.assertRaises(ValueError):self.pack()
                self.m=old
    def test_reject_motion_or_incomplete_background(self):
        for change in ({'review_mode':'production'},{'walkable':[[[0,0],[10,0],[10,10]]]}, {'layers':[dict(asset='base',rect=[0,0,1200,1080],z=0)]}):
            with self.subTest(change=change):
                old=copy.deepcopy(self.m);self.m.update(change)
                with self.assertRaises(ValueError):self.pack()
                self.m=old
        self.m['review_workstations']=self.m['review_workstations'][1:]
        with self.assertRaises(ValueError):self.pack()
    def test_project_roster_exact_without_approval(self):
        scene=self.pack().public;project={'repo':MONOLITH,'roles':{'director':'Director','lead':'Lead','pixel-art':'Art'}};before=copy.deepcopy((project,scene));v=requirements(project,scene)
        self.assertEqual(v['workstation_evidence'],dict.fromkeys(project['roles'],'integrated-workstation-review'));self.assertEqual(v['unillustrated_roles'],['pixel-art']);self.assertEqual(v['companions'],['kapi']);self.assertFalse(v['physical_layout_verified']);self.assertFalse(v['production_navigation']);self.assertEqual((project,scene),before)
        for roles in ({'director':'Director','lead':'Lead'},{**project['roles'],'new':'New'},{'director':'Director','lead':'Lead','unknown':'Unknown'}):
            with self.assertRaises(ValueError):requirements({**project,'roles':roles},scene)


class Runtime(unittest.TestCase):
    def setUp(self):
        self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e;apply_direction_c(self.e);self.root=Path(self.t.tmp.name)/'layout';self.m=layout_fixture(self.root);self.pack=ScenePack(self.root)
    def tearDown(self):self.t.tearDown()
    req=test_session_scope.Scope.req
    def test_offline_only_and_scoped(self):
        with self.assertRaises(ValueError):create_app(self.e,self.pack)
        with self.assertRaises(ValueError):create_app(self.e,self.pack,offline=True,release_identity={'mode':'verified'})
        with self.assertRaises(ValueError):create_app(self.e,{PILOT:self.pack},offline=True)
        before=[self.e.get(x) for x in (MONOLITH,PILOT)]
        self.app=create_app(self.e,self.pack,offline=True,default_project=MONOLITH)
        v=self.req('/api/view',MONOLITH)[1];self.assertEqual(len(v['scene']['review_workstations']),3);self.assertEqual(v['studio_layout']['unillustrated_roles'],['pixel-art']);self.assertEqual(v['studio_layout']['workstation_evidence']['pixel-art'],'integrated-workstation-review');self.assertFalse(v['studio_layout']['production_navigation']);self.assertIsNone(self.req('/api/view',PILOT)[1]['scene']);self.assertEqual(self.req('/scene-assets/'+self.m['id']+'/base',PILOT)[0],404);self.assertEqual(self.req('/scene-assets/'+self.m['id']+'/base',MONOLITH)[1],self.pack.files['base']);self.assertEqual([self.e.get(x) for x in (MONOLITH,PILOT)],before)
        self.m['review_workstations'][-1]['role']='unconfigured';(self.root/'scene.json').write_text(json.dumps(self.m))
        with self.assertRaises(ValueError):create_app(self.e,ScenePack(self.root),offline=True)

if __name__=='__main__':unittest.main()
