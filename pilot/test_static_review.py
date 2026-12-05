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
   # Test source-only grounding with exact source hashes and provisional positions.
   shadows=[];sc={}
   for ident,(pos,_,_) in PLACEMENTS.items():
    a,b=asset(ident+'-contact',128,40,dict(actor=ident,position=pos,scale=1,anchor=[64,20],rect=[pos[0]-64,pos[1]-20,128,40],z=pos[1]-1));shadows.append(a);sc[a['path']]=b
   g=dict(assets=shadows,source_archive_hashes={'B02-r2':sources['mon-art-003-b02-r1'],'B04-r1':sources['mon-art-003-b04-r1']})
   sc['grounding.json']=json.dumps(g).encode();grounded=dict(sources);grounded['mon-art-003-b07-r1']=make_batch(reg,root,'mon-art-003-b07-r1','interactions',sc)
   out_g=root/'grounded';compose(reg,out_g,1,grounded);p_g=ScenePack(out_g)
   self.assertEqual(len(p_g.files),11);self.assertEqual(len(p_g.public['layers']),4)
   self.assertEqual([l['z'] for l in p_g.public['layers'][-3:]],[504,499,534]);self.assertEqual(p_g.public['navigation'],{'nodes':[],'edges':[]})
   with self.assertRaisesRegex(ValueError,'100%'):compose(reg,root/'wrong-scale',.85,grounded)
   compose(reg,root/'unshadowed',.85,grounded,include_grounding=False);self.assertEqual(len(ScenePack(root/'unshadowed').files),8)
   # Altered shadow metadata in installed files must fail registry integrity checks.
   installed=reg.root('mon-art-003-b07-r1')/'grounding.json';original=installed.read_bytes();g['assets'][0]['z']=0;installed.write_text(json.dumps(g))
   with self.assertRaises(ValueError):compose(reg,root/'tampered',1,grounded)
   installed.write_bytes(original)
   out=root/'review';ev=compose(reg,out,.85,sources);p=ScenePack(out)
   self.assertEqual(p.public['review_mode'],'static-internal');self.assertEqual(len(p.files),8);self.assertEqual(p.public['actors'][1]['portraits'],{'neutral':'lead-developer-neutral','concerned':'lead-developer-concerned'});self.assertEqual(len(p.public['actors']),3);self.assertEqual(p.public['actors'][0]['scale'],.85);self.assertNotIn('role',p.public['actors'][2]);self.assertEqual(ev['creative_status'],'review-only');self.assertEqual(reg.selections(),[])
   self.assertTrue(all(len(a['clips']['idle']['frames'])==1 for a in p.public['actors']))
   # Synthetic texture validation only, no production motion or approval.
   m=json.loads((out/'scene.json').read_text())
   for ident,ww in [('prop-normal',90),('prop-pending',90)]:
    a,b=asset(ident,ww,76)
    if ident=='prop-pending':
     # A distinct valid PNG byte stream with same dimensions.
     b=b+b'fixture';a['sha256']=hashlib.sha256(b).hexdigest()
    (out/a['path']).write_bytes(b);m['assets'].append(a)
   m['approval_prop']={'rect':[310,306,90,76],'z':497,'normal':'prop-normal','pending-review':'prop-pending','hotspot':{'role':'director','rect':[316,314,82,66]}}
   (out/'scene.json').write_text(json.dumps(m));self.assertEqual(ScenePack(out).public['approval_prop']['pending-review'],'prop-pending')
   m['approval_prop']['hotspot']['rect']=[0,0,82,66];(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
   m['approval_prop']['hotspot']['rect']=[316,314,82,66];m['layers'].append({'asset':'prop-normal','rect':[310,306,90,76],'z':497});(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
   m['layers'].pop();(out/'scene.json').write_text(json.dumps(m))
   for ident in ('lead-normal','lead-pending'):
    a,b=asset(ident,40,42);b=b+ident.encode();a['sha256']=hashlib.sha256(b).hexdigest();(out/a['path']).write_bytes(b);m['assets'].append(a)
   m['lead_prop']={'rect':[1134,235,40,42],'z':275,'normal':'lead-normal','delivery-awaiting-lead-review':'lead-pending','hotspot':{'role':'lead','rect':[1140,237,30,37]}}
   (out/'scene.json').write_text(json.dumps(m));self.assertEqual(ScenePack(out).public['lead_prop']['hotspot']['role'],'lead')
   m['lead_prop']['hotspot']['role']='director';(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
   m['lead_prop']['hotspot']['role']='lead';m['lead_prop']['rect']=[310,306,40,42];m['lead_prop']['hotspot']['rect']=[310,306,30,37];(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
   del m['lead_prop'];(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):compose(reg,out,.85,sources)
   m=json.loads((out/'scene.json').read_text());m['actors'][0]['clips']['idle']['frames']*=2;(out/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(out)
if __name__=='__main__':unittest.main()
