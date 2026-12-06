"""Cross-view stationary art proof. All fixtures are synthetic, never production art."""
import copy,hashlib,json,unittest
from pathlib import Path
from launch import create_app
from studio_directory import RoomCatalog,planned,directory_view
from test_scene import png
import test_studio_directory
from test_studio_directory import write_room
from test_room_interaction import room_pose
from test_reset import MONOLITH,PILOT


def add_paired_pose(path,project):
    path=Path(path);m=json.loads(path.read_text());floor='floor-1'
    entry=m.get('overviews',{}).get(floor)
    if not entry:
        entry=write_room(path.parent,project['repo'],'overview-'+floor,actor=False);entry.pop('portals')
        rooms=[r for r in planned(project)['rooms'] if r['floor']==floor]
        entry['regions']=[dict(room=r['id'],rect=[(i%4)*80,(i//4)*80,75,75]) for i,r in enumerate(rooms)]
        m.setdefault('overviews',{})[floor]=entry
    folder=path.parent/entry['directory'];scene=folder/'scene.json';s=json.loads(scene.read_text())
    for name,w,h,color in [('overview-sprite',12,18,b'\xaa\x22\x33\xff'),('overview-foreground',14,8,b'\x11\x55\x77\xff')]:
        raw=png(w,h,lambda x,y:color);(folder/(name+'.png')).write_bytes(raw)
        s['assets'].append(dict(id=name,path=name+'.png',size=[w,h],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='test only',provenance='synthetic fixture'))
    x,y,_,_=next(r['rect'] for r in entry['regions'] if r['room']=='office-1')
    raw=json.dumps(s).encode();scene.write_bytes(raw);entry['scene_sha256']=hashlib.sha256(raw).hexdigest()
    entry['pose_previews']=[dict(room='office-1',actor='lead-fixture',role='lead',detail_scene_sha256=m['rooms']['office-1']['scene_sha256'],detail_pose_sha256=hashlib.sha256((path.parent/'office-1'/'seated.png').read_bytes()).hexdigest(),sprite=dict(asset='overview-sprite',rect=[x+20,y+20,12,18]),foreground=[dict(asset='overview-foreground',rect=[x+19,y+30,14,8])])]
    path.write_text(json.dumps(m));return entry['pose_previews'][0]


class PairedPose(unittest.TestCase):
    def setUp(self):
        self.d=test_studio_directory.Directory();self.d.setUp();self.path=self.d.path;self.p=self.d.project;room_pose(self.path);self.expected=add_paired_pose(self.path,self.p)
    def tearDown(self):self.d.tearDown()
    def catalog(self):
        c=RoomCatalog(self.path);c.program(self.p);return c
    def mutate(self,fn):self.d.mutate_manifest(lambda m:fn(m['overviews']['floor-1']['pose_previews'][0]))
    def test_exact_pair_readonly_and_project_scope(self):
        c=self.catalog();before=[self.d.e.get(r) for r in (MONOLITH,PILOT)];self.d.app=create_app(self.d.e,offline=True,default_project=PILOT,room_catalogs={PILOT:c});d=self.d.read()[1]['studio_directory'];self.assertEqual(d['overviews']['floor-1']['pose_previews'],[self.expected]);self.assertFalse(d['activity_telemetry']);self.assertFalse(d['production_navigation']);self.assertEqual(d['overviews']['floor-1']['asset'],'base');self.assertEqual(c.overviews['floor-1']['pack'].public['actors'],[])
        for asset in ('overview-sprite','overview-foreground'):
            route='/scene-assets/room-overview-floor-1/'+asset;self.assertEqual(self.d.req(route,PILOT),(200,c.overviews['floor-1']['pack'].files[asset]));self.assertEqual(self.d.req(route,MONOLITH)[0],404)
        self.assertEqual([self.d.e.get(r) for r in (MONOLITH,PILOT)],before)
    def test_actor_and_role_binding(self):
        self.mutate(lambda v:v.update(actor='other'))
        with self.assertRaisesRegex(ValueError,'actor/role'):self.catalog()
        self.mutate(lambda v:v.update(actor='lead-fixture',role='director'))
        with self.assertRaisesRegex(ValueError,'actor/role'):self.catalog()
    def test_detail_manifest_and_pose_pins(self):
        self.mutate(lambda v:v.update(detail_scene_sha256='0'*64))
        with self.assertRaisesRegex(ValueError,'exact detail manifest'):self.catalog()
        self.mutate(lambda v:v.update(detail_scene_sha256=self.expected['detail_scene_sha256'],detail_pose_sha256='0'*64))
        with self.assertRaisesRegex(ValueError,'exact detail manifest'):self.catalog()
    def test_no_unassigned_or_out_of_bounds_pair(self):
        self.mutate(lambda v:v.update(room='office-10'))
        with self.assertRaisesRegex(ValueError,'unique authored room'):self.catalog()
        self.mutate(lambda v:v.update(room='office-1',sprite={'asset':'overview-sprite','rect':[300,300,12,18]}))
        with self.assertRaisesRegex(ValueError,'mapped room'):self.catalog()
    def test_no_duplicate_or_unused_art(self):
        self.mutate(lambda v:v.update(foreground=[]))
        with self.assertRaisesRegex(ValueError,'unbound texture'):self.catalog()
        self.mutate(lambda v:v.update(foreground=[v['sprite']]))
        with self.assertRaisesRegex(ValueError,'separate native'):self.catalog()
    def test_detail_revision_invalidation(self):
        self.d.mutate_scene('office-1',lambda s:s['review_pose'].update(label='Revised pose'))
        with self.assertRaisesRegex(ValueError,'exact detail manifest'):self.catalog()

if __name__=='__main__':unittest.main()
