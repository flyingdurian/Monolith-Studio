"""Stationary in-room pose contract, native region identity, and project scope."""
import copy,hashlib,json,unittest
from pathlib import Path
from studio_directory import RoomCatalog
import test_studio_directory
from test_scene import png
from test_reset import MONOLITH,PILOT
from launch import create_app


def room_pose(path):
    path=Path(path);m=json.loads(path.read_text());folder=path.parent/'office-1';scene=folder/'scene.json';s=json.loads(scene.read_text())
    def asset(ident,w,h,rgba):
        raw=png(w,h,lambda x,y:rgba);name=ident+'.png';(folder/name).write_bytes(raw);s['assets'].append(dict(id=ident,path=name,size=[w,h],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='test only',provenance='synthetic independent pose fixture'))
    asset('seated',32,48,b'\xcc\x11\x22\xff');asset('chair-front',30,20,b'\x11\x44\xcc\xff')
    s['review_pose']=dict(actor='lead-fixture',label='Stationary seated fixture',region=[190,130,55,70],asset='seated',position=[212,185],anchor=[16,48],z=101,remove_layers=[],layers=[dict(asset='chair-front',rect=[200,170,30,20],z=102)])
    raw=json.dumps(s).encode();scene.write_bytes(raw);m['rooms']['office-1']['scene_sha256']=hashlib.sha256(raw).hexdigest();path.write_text(json.dumps(m));return s


class RoomInteraction(unittest.TestCase):
    def setUp(self):
        self.d=test_studio_directory.Directory();self.d.setUp();self.path=self.d.path;self.project=self.d.project;self.s=room_pose(self.path)
    def tearDown(self):self.d.tearDown()
    def catalog(self):
        c=RoomCatalog(self.path);c.program(self.project);return c
    def test_pose_exact_assigned_workstation_and_readonly_scope(self):
        c=self.catalog();self.d.app=create_app(self.d.e,offline=True,default_project=PILOT,room_catalogs={PILOT:c});before=[self.d.e.get(x) for x in (MONOLITH,PILOT)];self.assertEqual(self.d.read('office-1')[1]['scene']['review_pose'],self.s['review_pose']);self.assertNotIn('review_pose',self.d.read()[1]['scene']);self.assertIsNone(self.d.read(repo=MONOLITH)[1]['scene'])
        url='/scene-assets/room-office-1/seated';self.assertEqual(self.d.req(url,PILOT),(200,c.packs['office-1'].files['seated']));self.assertEqual(self.d.req(url,MONOLITH)[0],404);self.assertEqual([self.d.e.get(x) for x in (MONOLITH,PILOT)],before)
        with self.assertRaises(ValueError):create_app(self.d.e,room_catalogs={PILOT:c})
    def test_pose_must_be_within_station(self):
        self.d.mutate_scene('office-1',lambda s:s['review_pose'].update(region=[130,125,115,115]))
        with self.assertRaisesRegex(ValueError,'within assigned workstation'):self.catalog()
    def test_pose_cannot_reuse_signage_asset_or_region(self):
        def set_sign(rect,patch):
            self.d.mutate_manifest(lambda m:m['rooms']['office-1'].update(identity=[dict(id='sign',kind='project-name',target=None,rect=rect,style='gold',baseline=self.project['name'] if patch else '',patch=patch)]))
        set_sign([0,0,32,48],'seated')
        with self.assertRaisesRegex(ValueError,'independent native texture'):self.catalog()
        set_sign([197,140,32,48],None)
        with self.assertRaisesRegex(ValueError,'overlap doorway or identity'):self.catalog()
    def test_multi_actor_or_role_never_allowed_in_pose_room(self):
        self.d.mutate_scene('office-1',lambda s:s['actors'].append({**copy.deepcopy(s['actors'][0]),'id':'other','role':None}))
        with self.assertRaisesRegex(ValueError,'one assigned actor'):self.catalog()

if __name__=='__main__':unittest.main()
