"""Synthetic pose/occlusion fixture. Colored blocks are test pixels, never artwork."""
import copy, hashlib, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from test_scene import fixture, png
from scene_pack import ScenePack
from art_decisions import check_runtime_pack, REJECTED_ENVIRONMENT_TEXTURES
from launch import create_app
from direction_c import apply_direction_c
from test_reset import MONOLITH, PILOT
import test_reset
import test_session_scope


def pose_fixture(root):
    root=Path(root);m=fixture(root)
    m.update(version='1.1',id='synthetic-pose-review',review_mode='static-internal',hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]})
    a=m['actors'][0];a.update(id='creative-director',name='Director fixture',position=[400,650],anchor=[64,128],scale=1,depth='feet',z=0);a['clips']['idle']['frames']=a['clips']['idle']['frames'][:1];a['clips']['idle']['loop']=False
    # Actual rendered source colors are distinct, so tests detect wrong draw order.
    raw=png(256,128,lambda x,y:b'\xee\xbb\x22\xff');(root/'crew.png').write_bytes(raw);next(a for a in m['assets'] if a['id']=='crew')['sha256']=hashlib.sha256(raw).hexdigest()
    def add(ident,w,h,color):
        raw=png(w,h,lambda x,y:color);path=ident+'.png';(root/path).write_bytes(raw)
        m['assets'].append(dict(id=ident,path=path,size=[w,h],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='Synthetic test fixture',provenance='Occlusion regression only'))
    add('standing-shadow',60,20,b'\x11\x22\x33\xff');a['contact_shadow']={'asset':'standing-shadow','anchor':[30,10]}
    add('original-chair',100,120,b'\x50\x60\x70\xff');m['layers'].append(dict(asset='original-chair',rect=[750,330,100,120],z=400))
    add('seat-back',100,120,b'\x00\x99\x00\xff')
    add('authored-seat',80,100,b'\xcc\x11\x22\xff')
    add('desk-front',100,45,b'\x11\x44\xcc\xff')
    m['review_pose']={'actor':'creative-director','label':'Seated fixture','region':[700,300,200,200],'asset':'authored-seat','position':[800,400],'anchor':[40,60],'z':401,'remove_layers':['original-chair'],'layers':[dict(asset='seat-back',rect=[750,330,100,120],z=400),dict(asset='desk-front',rect=[750,400,100,45],z=402)]}
    (root/'scene.json').write_text(json.dumps(m));return m


class PoseValidation(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=pose_fixture(self.root)
    def tearDown(self):self.tmp.cleanup()
    def pack(self):
        (self.root/'scene.json').write_text(json.dumps(self.m));return ScenePack(self.root)
    def test_exact_separate_pose(self):
        p=self.pack();self.assertEqual(p.public['review_pose'],self.m['review_pose']);self.assertEqual(p.public['actors'],self.m['actors']);self.assertEqual(p.public['layers'],self.m['layers']);self.assertNotIn('path',p.public['assets'][-1])
    def test_reject_pose_outside_region_or_ordinary_sprite(self):
        for change in ({'position':[0,0]},{'anchor':[81,60]},{'position':[800.5,400]},{'asset':'crew'},{'asset':'standing-shadow'},{'actor':'invented'},{'scale':2},{'z':float('inf')}):
            with self.subTest(change=change):
                old=copy.deepcopy(self.m);self.m['review_pose'].update(change)
                with self.assertRaises(ValueError):self.pack()
                self.m=old
    def test_reject_base_or_out_of_scope_furniture(self):
        for change in ({'remove_layers':['base']},{'remove_layers':['original-chair','original-chair']},{'layers':[]},{'layers':[dict(asset='seat-back',rect=[0,0,100,120],z=400)]},{'layers':[dict(asset='seat-back',rect=[750,330,99,120],z=400)]},{'layers':[dict(asset='authored-seat',rect=[760,340,80,100],z=403)]}):
            with self.subTest(change=change):
                old=copy.deepcopy(self.m);self.m['review_pose'].update(change)
                with self.assertRaises(ValueError):self.pack()
                self.m=old
    def test_stationary_only(self):
        for change in ({'version':'1.0'},{'review_mode':'production'},{'walkable':[[[0,0],[10,0],[10,10]]]},{'review_workstations':[]}):
            with self.subTest(change=change):
                old=copy.deepcopy(self.m);self.m.update(change)
                with self.assertRaises(ValueError):self.pack()
                self.m=old
    def test_rejected_environment_gate(self):
        # Use exact hash substitution, not private artwork in the repository.
        import art_decisions
        raw=b'synthetic rejected environment';h=hashlib.sha256(raw).hexdigest()
        self.assertIn('7cd35ffec30b93719a0eb53329050107163eeb53f09a942347119eec7a4eab6e',REJECTED_ENVIRONMENT_TEXTURES)
        art_decisions.REJECTED_ENVIRONMENT_TEXTURES.add(h)
        try:
            with self.assertRaisesRegex(ValueError,'ART-H'):check_runtime_pack(SimpleNamespace(project=MONOLITH,public={'id':'renamed'},files={'renamed':raw}))
        finally:art_decisions.REJECTED_ENVIRONMENT_TEXTURES.remove(h)


class PoseRuntime(unittest.TestCase):
    def setUp(self):
        self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e;apply_direction_c(self.e);self.root=Path(self.t.tmp.name)/'pose';self.m=pose_fixture(self.root);self.pack=ScenePack(self.root)
    def tearDown(self):self.t.tearDown()
    req=test_session_scope.Scope.req
    def test_explicit_offline_and_scoped(self):
        with self.assertRaises(ValueError):create_app(self.e,self.pack)
        with self.assertRaises(ValueError):create_app(self.e,self.pack,offline=True,release_identity={'mode':'verified'})
        with self.assertRaises(ValueError):create_app(self.e,{PILOT:self.pack},offline=True)
        before=[self.e.get(x) for x in (MONOLITH,PILOT)];self.app=create_app(self.e,self.pack,offline=True,default_project=MONOLITH)
        self.assertEqual(self.req('/api/view',MONOLITH)[1]['scene']['review_pose'],self.m['review_pose']);self.assertIsNone(self.req('/api/view',PILOT)[1]['scene']);self.assertEqual(self.req('/scene-assets/'+self.m['id']+'/authored-seat',PILOT)[0],404);self.assertEqual(self.req('/scene-assets/'+self.m['id']+'/authored-seat',MONOLITH)[1],self.pack.files['authored-seat']);self.assertEqual([self.e.get(x) for x in (MONOLITH,PILOT)],before)

if __name__=='__main__':unittest.main()
