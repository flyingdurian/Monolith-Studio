"""Actual single-pose art review, no placeholder standing character."""
import hashlib,json,unittest
from pathlib import Path
import test_studio_directory
from test_room_interaction import room_pose
from studio_directory import RoomCatalog
from test_reset import MONOLITH,PILOT
from launch import create_app

def empty_pose(path):
    path=Path(path);m=json.loads(path.read_text());folder=path.parent/'office-1';f=folder/'scene.json';s=json.loads(f.read_text());pose=s['review_pose'];pose['empty_default']=True
    a=s['actors'][0];a.update(position=pose['position'],anchor=pose['anchor'],z=pose['z'],scale=1,depth='fixed',clips={'idle':dict(asset=pose['asset'],loop=False,frames=[dict(rect=[0,0,32,48],ms=1000)])})
    s['assets']=[a for a in s['assets'] if a['id']!='crew'];(folder/'crew.png').unlink()
    raw=json.dumps(s).encode();f.write_bytes(raw);m['rooms']['office-1']['scene_sha256']=hashlib.sha256(raw).hexdigest();path.write_text(json.dumps(m));return s

class EmptyOfficePose(unittest.TestCase):
    def setUp(self):
        self.d=test_studio_directory.Directory();self.d.setUp();room_pose(self.d.path);self.s=empty_pose(self.d.path)
    def tearDown(self):self.d.tearDown()
    def catalog(self):
        c=RoomCatalog(self.d.path);c.program(self.d.project);return c
    def test_single_asset_and_exact_scope(self):
        c=self.catalog();before=self.d.e.get(PILOT);self.d.app=create_app(self.d.e,offline=True,default_project=PILOT,room_catalogs={PILOT:c});view=self.d.read('office-1')[1];self.assertTrue(view['scene']['review_pose']['empty_default']);self.assertEqual(view['scene']['actors'][0]['clips']['idle']['asset'],'seated');self.assertEqual(self.d.req('/scene-assets/room-office-1/seated',MONOLITH)[0],404);self.assertEqual(before,self.d.e.get(PILOT))
    def test_invalid_transform(self):
        self.d.mutate_scene('office-1',lambda s:s['actors'][0].update(position=[200,180]))
        with self.assertRaisesRegex(ValueError,'empty-office preview'):self.catalog()
    def test_reject_nonboolean(self):
        self.d.mutate_scene('office-1',lambda s:s['review_pose'].update(empty_default='yes'))
        with self.assertRaisesRegex(ValueError,'empty default flag'):self.catalog()
    def test_ordinary_comparison_still_requires_distinct_asset(self):
        self.d.mutate_scene('office-1',lambda s:s['review_pose'].pop('empty_default'))
        with self.assertRaisesRegex(ValueError,'separately authored'):self.catalog()
if __name__=='__main__':unittest.main()
