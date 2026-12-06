"""Synthetic identity/overview contracts; private art is validated separately."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from studio_directory import RoomCatalog,planned,directory_view
from studio_identity import resolve_signs
from test_studio_directory import catalog_fixture,write_room
from test_reset import PILOT,MONOLITH
from test_scene import png
import test_reset,test_session_scope
from direction_c import apply_direction_c
from launch import create_app

class IdentityOverview(unittest.TestCase):
    def setUp(self):
        self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e;apply_direction_c(self.e);self.project=self.e.get(PILOT);self.root=Path(self.t.tmp.name)/'identity';self.path=catalog_fixture(self.root,self.project);self.m=json.loads(self.path.read_text())
        self.room='floor-1-hub';folder=self.root/self.room;scene=json.loads((folder/'scene.json').read_text());raw=png(40,20,lambda x,y:b'\xf1\xd4\x90\xff');(folder/'sign.png').write_bytes(raw);scene['assets'].append(dict(id='sign',path='sign.png',size=[40,20],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='test only',provenance='synthetic test patch'));b=json.dumps(scene).encode();(folder/'scene.json').write_bytes(b);self.m['rooms'][self.room]['scene_sha256']=hashlib.sha256(b).hexdigest();self.sign=dict(id='studio-name',kind='project-name',target=None,rect=[80,20,40,20],style='gold',baseline=self.project['name'],patch='sign');self.m['rooms'][self.room]['identity']=[self.sign];self.save()
    def tearDown(self):self.t.tearDown()
    def save(self):self.path.write_text(json.dumps(self.m))
    def catalog(self):self.save();return RoomCatalog(self.path)
    def add_overview(self):
        f='floor-1';entry=write_room(self.root,self.project['repo'],'overview-'+f,actor=False);entry.pop('portals');rooms=[r for r in planned(self.project)['rooms'] if r['floor']==f];entry['regions']=[dict(room=r['id'],rect=[(i%4)*80,(i//4)*80,75,75]) for i,r in enumerate(rooms)];self.m['overviews']={f:entry};return entry
    def test_identity_exact_patch_and_rebrand(self):
        c=self.catalog();before=copy.deepcopy(self.project);d,_=directory_view(self.project,c,self.room);self.assertEqual(d['signage'][0]['asset'],'sign');self.assertEqual(d['signage'][0]['text'],self.project['name']);other=copy.deepcopy(self.project);other['name']='New project';d,_=directory_view(other,c,self.room);self.assertIsNone(d['signage'][0]['asset']);self.assertEqual(d['signage'][0]['text'],'New project');self.assertEqual(directory_view(self.project,c,'office-1')[0]['signage'],[]);self.assertEqual(before,self.project)
    def test_unknown_room_target_and_bad_patch(self):
        self.sign.update(kind='room-title',target='office-99');c=self.catalog();self.assertRaisesRegex(ValueError,'unknown room',c.program,self.project);self.sign.update(kind='project-name',target=None,patch='base');self.assertRaises(ValueError,self.catalog)
    def test_overlapping_surfaces_and_out_of_bounds(self):
        self.m['rooms'][self.room]['identity'].append({**self.sign,'id':'other-sign'});self.assertRaises(ValueError,self.catalog);self.m['rooms'][self.room]['identity'].pop();self.sign['rect']=[310,0,40,20];self.assertRaises(ValueError,self.catalog)
    def test_logo_does_not_reuse_foreign_project(self):
        mark={**self.sign,'kind':'project-mark','baseline':PILOT};plan=planned(self.project);self.assertEqual(resolve_signs([mark],self.project,plan)[0]['asset'],'sign');self.assertIsNone(resolve_signs([mark],{**self.project,'repo':'different/project'},plan)[0]['asset']);self.assertEqual(resolve_signs([mark],{**self.project,'repo':'different/project'},plan)[0]['text'],'')
    def test_authored_overview_complete_and_scoped(self):
        self.add_overview();c=self.catalog();c.program(self.project);self.app=create_app(self.e,offline=True,default_project=PILOT,room_catalogs={PILOT:c});req=test_session_scope.Scope.req.__get__(self);before=self.e.get(PILOT);d=req('/api/view',PILOT)[1]['studio_directory'];o=d['overviews']['floor-1'];self.assertEqual(len(o['regions']),len([r for r in d['rooms'] if r['floor']=='floor-1']));self.assertNotIn('floor-2',d['overviews']);path='/scene-assets/'+o['scene_id']+'/'+o['asset'];self.assertEqual(req(path,PILOT)[0],200);self.assertEqual(req(path,MONOLITH)[0],404);self.assertEqual(self.e.get(PILOT),before)
    def test_incomplete_overview_and_overlapping_regions_rejected(self):
        entry=self.add_overview();last=entry['regions'].pop();c=self.catalog();self.assertRaisesRegex(ValueError,'map every planned room',c.program,self.project);entry['regions'].append(last);entry['regions'][-1]['rect']=entry['regions'][0]['rect'];self.assertRaisesRegex(ValueError,'overlap',self.catalog)

if __name__=='__main__':unittest.main()
