import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from test_scene import fixture
from art_intake import intake
class ArtIntakeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  fixture(self.root/'source');self.data=(self.root/'source/base.png').read_bytes()
  self.manifest={'version':'1.0','project':'flyingdurian/Monolith-Studio','assignment':'MON-ART-003','id':'mon-art-003-b01-r1','stage':'environment','creative_status':'review-only','files':[{'path':'exports/base.png','kind':'clean-base','sha256':hashlib.sha256(self.data).hexdigest(),'bytes':len(self.data),'license':'fixture only','provenance':'synthetic test'}]}
 def tearDown(self):self.tmp.cleanup()
 def pack(self,extra=None,wrong=False):
  p=self.root/'batch.zip'
  with zipfile.ZipFile(p,'w') as z:
   z.writestr('batch.json',json.dumps(self.manifest));z.writestr('exports/base.png',self.data if not wrong else b'x'*len(self.data))
   if extra:z.writestr(extra,b'x')
  return p,hashlib.sha256(p.read_bytes()).hexdigest()
 def test_base_only_and_immutable(self):
  p,h=self.pack();r,d=intake(p,h,self.root/'store');self.assertTrue(r['runtime_scene_validated']);self.assertEqual(r['scene_size'],[1600,900]);self.assertEqual(r['actor_count'],0);self.assertEqual((d/'exports/base.png').read_bytes(),self.data);self.assertEqual(r['creative_status'],'review-only');self.assertEqual((d/'archive.zip').read_bytes(),p.read_bytes())
  with self.assertRaises(ValueError):intake(p,h,self.root/'store')
 def test_archive_hash(self):
  p,h=self.pack()
  with self.assertRaises(ValueError):intake(p,'0'*64,self.root/'store')
 def test_file_hash(self):
  p,h=self.pack(wrong=True)
  with self.assertRaises(ValueError):intake(p,h,self.root/'store')
  self.assertFalse((self.root/'store'/self.manifest['id']).exists())
 def test_path_traversal(self):
  p,h=self.pack(extra='../escape.png')
  with self.assertRaises(ValueError):intake(p,h,self.root/'store')
 def test_undeclared(self):
  p,h=self.pack(extra='extra.png')
  with self.assertRaises(ValueError):intake(p,h,self.root/'store')
 def test_wrong_creative_status(self):
  self.manifest['creative_status']='accepted';p,h=self.pack()
  with self.assertRaises(ValueError):intake(p,h,self.root/'store')
 def test_master_only(self):
  self.manifest.update(id='mon-art-003-b03-r1',stage='character-masters');self.manifest['files'][0]['kind']='character-master';p,h=self.pack();r,d=intake(p,h,self.root/'store');self.assertFalse(r['runtime_scene_validated']);self.assertFalse((d/'scene.json').exists())
if __name__=='__main__':unittest.main()
