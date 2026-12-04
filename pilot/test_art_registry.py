import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from art_registry import Registry
from test_scene import fixture
from art_intake import intake
PROJECT='flyingdurian/Monolith-Studio'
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
 def test_wrong_hash_and_project(self):
  row,h=self.receive()
  with self.assertRaises(ValueError):self.reg.register(row['id'],'0'*64)
  with self.assertRaises(ValueError):self.reg.select('other/project',row['id'])
if __name__=='__main__':unittest.main()
