import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from scene_pack import ScenePack
from test_scene import fixture,png
from art_decisions import check_runtime_pack

def ambient_fixture(root):
 root=Path(root);m=fixture(root);m.update(id='ambient-test-only',version='1.1',review_mode='static-internal',hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]})
 a=m['actors'][0];a['id']='creative-director';a['clips']['idle']['frames']=a['clips']['idle']['frames'][:1];a['clips']['idle']['loop']=False
 data=png(40,20,lambda x,y:b'\xff\x00\x00\xff' if x<20 else b'\x00\xff\x00\xff');(root/'ambient.png').write_bytes(data)
 m['assets'].append(dict(id='ambient',path='ambient.png',size=[40,20],sha256=hashlib.sha256(data).hexdigest(),filter='nearest',license='test-only',provenance='synthetic fixture'))
 m['ambient_layers']=[dict(id='monitor-test',purpose='monitor',asset='ambient',rect=[100,100,20,20],z=1,frames=[dict(rect=[0,0,20,20],ms=250),dict(rect=[20,0,20,20],ms=250)])]
 (root/'scene.json').write_text(json.dumps(m));return m
class AmbientTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=ambient_fixture(self.root)
 def tearDown(self):self.tmp.cleanup()
 def write(self): (self.root/'scene.json').write_text(json.dumps(self.m))
 def test_ambient_is_separate_from_character_motion(self):
  s=ScenePack(self.root);check_runtime_pack(s);self.assertEqual(s.public['ambient_layers'][0]['purpose'],'monitor');self.assertEqual(s.public['navigation']['nodes'],[]);self.assertEqual(len(s.public['actors'][0]['clips']['idle']['frames']),1)
 def test_master_diagnostic_label_is_static_only(self):
  self.m['character_review']='master-scale-diagnostic';self.write();self.assertEqual(ScenePack(self.root).public['character_review'],'master-scale-diagnostic')
  self.m.pop('review_mode');self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_invalid_ambient_bounds_purpose_duration_reuse_and_static_gate(self):
  for changes in ({'purpose':'walk'},{'rect':[1590,100,20,20]},{'asset':'crew'},{'frames':[{'rect':[0,0,20,20],'ms':10},{'rect':[20,0,20,20],'ms':250}]},{'frames':[{'rect':[0,0,10,20],'ms':250},{'rect':[20,0,20,20],'ms':250}]}):
   with self.subTest(changes=changes):
    prior=copy.deepcopy(self.m);self.m['ambient_layers'][0].update(changes);self.write();self.assertRaises(ValueError,ScenePack,self.root);self.m=prior
  self.m['actors'][0]['clips']['idle']['frames']*=2;self.write();self.assertRaises(ValueError,ScenePack,self.root)
if __name__=='__main__':unittest.main()
