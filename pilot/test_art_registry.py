import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from art_registry import Registry
from test_scene import fixture,runtime_fixture
from art_intake import intake
PROJECT='flyingdurian/Monolith-Studio'
FIXTURE_ID='mon-art-003-b07-r999'
def registered_fixture(store):
 """Synthetic CI-only cumulative scene; no production art or repository writes."""
 with tempfile.TemporaryDirectory() as temp:
  root=Path(temp)/'scene';runtime_fixture(root)
  m={'version':'1.0','project':PROJECT,'assignment':'MON-ART-003','id':FIXTURE_ID,'stage':'interactions','creative_status':'review-only','scene':'scene.json','files':[]}
  archive=Path(temp)/'fixture.zip'
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
   for p in sorted(root.rglob('*')):
    if not p.is_file():continue
    name=p.relative_to(root).as_posix();data=p.read_bytes()
    m['files'].append(dict(path=name,kind='synthetic-scene-fixture',sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),license='test-only fixture',provenance='automated fixture, not production art'))
    z.writestr(name,data)
   z.writestr('batch.json',json.dumps(m))
  reg=Registry(store);row=reg.receive(archive,hashlib.sha256(archive.read_bytes()).hexdigest());reg.select(PROJECT,FIXTURE_ID);return row
class RegistryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.store=self.root/'store';self.reg=Registry(self.store)
  self.m=fixture(self.root/'fixture')
 def tearDown(self):self.tmp.cleanup()
 def archive(self,ident='mon-art-003-b01-r1',master=False):
  data=(self.root/'fixture/base.png').read_bytes()
  manifest={'version':'1.0','project':PROJECT,'assignment':'MON-ART-003','id':ident,'stage':'character-masters' if master else 'environment','creative_status':'review-only','files':[{'path':'exports/base.png','kind':'character-master' if master else 'clean-base','sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'license':'fixture only','provenance':'synthetic test'}]}
  p=self.root/(ident+'.zip')
  with zipfile.ZipFile(p,'w') as z:z.writestr('batch.json',json.dumps(manifest));z.writestr('exports/base.png',data)
  return p,hashlib.sha256(p.read_bytes()).hexdigest()
 def receive(self,ident='mon-art-003-b01-r1',master=False):
  p,h=self.archive(ident,master);return self.reg.receive(p,h),h
 def test_persistence_and_idempotence(self):
  row,h=self.receive();new=Registry(self.store);self.assertEqual(new.register(row['id'],h),row);self.assertEqual(len(new.view(PROJECT)['events']),1);self.assertEqual(new.list('other/project'),[]);self.assertTrue(row['review_selectable']);self.assertEqual(row['creative_status'],'review-only')
 def test_register_existing_intake(self):
  p,h=self.archive();receipt,_=intake(p,h,self.store);self.assertEqual(self.reg.register(receipt['id'],h)['verified_files'],1)
 def test_tampered_install_denied(self):
  row,h=self.receive();self.reg.select(PROJECT,row['id']);(self.store/row['id']/'exports/base.png').write_bytes(b'changed')
  with self.assertRaises(ValueError):self.reg.resolve()
  with self.assertRaises(ValueError):self.reg.register(row['id'],h)
 def test_manifest_tamper_denied(self):
  row,h=self.receive();self.reg.select(PROJECT,row['id']);p=self.store/row['id']/'scene.json';m=json.loads(p.read_text());m['layers'][0]['z']=99;p.write_text(json.dumps(m))
  with self.assertRaises(ValueError):self.reg.resolve()
 def test_review_selection_and_clear(self):
  row,h=self.receive();self.assertEqual(self.reg.resolve(),{});self.reg.select(PROJECT,row['id']);self.assertEqual(Registry(self.store).resolve()[PROJECT].public['size'],[1600,900]);self.reg.clear(PROJECT);self.assertEqual(self.reg.resolve(),{});self.assertEqual(len(self.reg.list()),1)
 def test_source_only_not_selectable(self):
  row,h=self.receive('mon-art-003-b03-r1',True);self.assertIsNone(row['scene']);self.assertFalse(row['review_selectable'])
  with self.assertRaises(ValueError):self.reg.select(PROJECT,row['id'])
 def test_later_rejection_blocks_existing_selection(self):
  row,h=self.receive();self.reg.select(PROJECT,row['id'])
  with patch.dict('art_registry.DECISIONS',{h:{'scene':row['scene']['id'],'evidence':'Director fixture'}}):
   self.assertEqual(self.reg.list()[0]['creative_status'],'rejected')
   with self.assertRaises(ValueError):self.reg.resolve()
   with self.assertRaises(ValueError):self.reg.select(PROJECT,row['id'])
 def test_cumulative_scene_inventory(self):
  row=registered_fixture(self.store);self.assertEqual(row['scene']['navigation_nodes'],3);self.assertEqual(row['scene']['layers'],2)
  self.assertEqual(row['scene']['actors'][2]['id'],'companion');self.assertIsNone(row['scene']['actors'][2]['role'])
  clip=row['scene']['actors'][1]['clips']['walk'];self.assertEqual(clip['frames'],2);self.assertEqual(clip['duration_ms'],400)
  self.assertNotIn(str(self.store),json.dumps(row));self.assertEqual(self.reg.resolve()[PROJECT].public['id'],'direction-c-fixture')
 def test_wrong_hash_and_project(self):
  row,h=self.receive()
  with self.assertRaises(ValueError):self.reg.register(row['id'],'0'*64)
  with self.assertRaises(ValueError):self.reg.select('other/project',row['id'])
if __name__=='__main__':unittest.main()
