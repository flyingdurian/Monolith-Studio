import tempfile,unittest,zipfile,json,hashlib
from pathlib import Path
from art_registry import Registry
from static_review import compose,PROJECT,PLACEMENTS
from scene_pack import ScenePack
from test_scene import png
def make_batch(reg,root,ident,stage,contents,scene=False):
 m=dict(version='1.0',project=PROJECT,assignment='MON-ART-003',id=ident,stage=stage,creative_status='review-only',files=[])
 if scene:m['scene']='scene.json'
 path=root/(ident+'.zip')
 with zipfile.ZipFile(path,'w') as z:
  for name,data in contents.items():
   m['files'].append(dict(path=name,kind='test-only',bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),license='synthetic test',provenance='test fixture'));z.writestr(name,data)
  z.writestr('batch.json',json.dumps(m))
 h=hashlib.sha256(path.read_bytes()).hexdigest();reg.receive(path,h);return h
class StaticReview(unittest.TestCase):
 def test_composition(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);reg=Registry(root/'intake');sources={}
   def asset(ident,w,h,extra=None):
    data=png(w,h);a=dict(id=ident,path=ident+'.png',size=[w,h],filter='linear',sha256=hashlib.sha256(data).hexdigest(),license='synthetic test',provenance='test');a.update(extra or {});return a,data
   a,b=asset('base',1672,941);env=dict(version='1.1',id='base-fixture',project=PROJECT,size=[1672,941],assets=[a],layers=[dict(asset='base',rect=[0,0,1672,941],z=0)],actors=[],hotspots=[],walkable=[])
   ident='mon-art-003-b02-r1';sources[ident]=make_batch(reg,root,ident,'occlusion',{'base.png':b,'scene.json':json.dumps(env).encode()},True)
   ma=[];pa=[];mc={};pc={}
   for ident,(_,role,_) in PLACEMENTS.items():
    a,b=asset(ident,128,160,dict(anchor=[64,156],scale=1,**({'role':role} if role else {})));ma.append(a);mc[a['path']]=b
    a,b=asset(ident+'-neutral',512,560,dict(actor=ident,expression='neutral'));pa.append(a);pc[a['path']]=b
   a,b=asset('lead-developer-concerned',512,560,dict(actor='lead-developer',expression='concerned'));pa.append(a);pc[a['path']]=b
   mc['miniatures.json']=json.dumps(dict(static_only=True,assets=ma)).encode();pc['portraits.json']=json.dumps(dict(assets=pa)).encode()
   for ident,stage,contents in [('mon-art-003-b04-r1','miniatures',mc),('mon-art-003-b06-r1','portraits',pc)]:sources[ident]=make_batch(reg,root,ident,stage,contents)
   out=root/'review';ev=compose(reg,out,.85,sources);p=ScenePack(out)
   self.assertEqual(p.public['review_mode'],'static-internal');self.assertEqual(len(p.files),8);self.assertEqual(p.public['actors'][1]['portraits'],{'neutral':'lead-developer-neutral','concerned':'lead-developer-concerned'});self.assertEqual(len(p.public['actors']),3);self.assertEqual(p.public['actors'][0]['scale'],.85);self.assertNotIn('role',p.public['actors'][2]);self.assertEqual(ev['creative_status'],'review-only');self.assertEqual(reg.selections(),[])
   self.assertTrue(all(len(a['clips']['idle']['frames'])==1 for a in p.public['actors']))
   with self.assertRaises(ValueError):compose(reg,out,.85,sources)
   m=json.loads((out/'scene.json').read_text());m['actors'][0]['clips']['idle']['frames']*=2;(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
if __name__=='__main__':unittest.main()
