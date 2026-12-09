import unittest,tempfile,json,hashlib,struct,zlib
from pathlib import Path
from scene_pack import ScenePack

def png(w,h,pixel=None):
 def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\x00'+b''.join(pixel(x,y) for x in range(w)) for y in range(h)) if pixel else (b'\x00'+b'\x44\x66\x77\xff'*w)*h))+chunk(b'IEND',b'')
def fixture(root):
 root=Path(root);root.mkdir(exist_ok=True,parents=True);a=[]
 for ident,w,h in [('base',1600,900),('crew',256,128),('portrait',512,768)]:
  b=png(w,h);p=root/(ident+'.png');p.write_bytes(b);a.append(dict(id=ident,path=p.name,size=[w,h],sha256=hashlib.sha256(b).hexdigest(),filter='nearest',license='test-only synthetic data',provenance='automated fixture, not production art'))
 m=dict(version='1.0',id='test-pack',project='flyingdurian/Monolith-Studio',size=[1600,900],assets=a,layers=[dict(asset='base',rect=[0,0,1600,900],z=0)],actors=[dict(role='director',position=[400,650],anchor=[64,128],scale=1.5,z=100,clips={'idle':dict(asset='crew',frames=[dict(rect=[0,0,128,128],ms=200),dict(rect=[128,0,128,128],ms=200)])},portraits={'neutral':'portrait'})],hotspots=[dict(role='director',rect=[320,450,260,250])],walkable=[[[0,0],[1600,0],[1600,900],[0,900]]]);(root/'scene.json').write_text(json.dumps(m));return m

def runtime_fixture(root):
    """Technical geometry fixture only, not production art."""
    root=Path(root);m=fixture(root);m['version']='1.1';m['id']='direction-c-fixture'
    m['navigation']={'nodes':[{'id':'start','position':[900,680]},{'id':'junction','position':[900,800]},{'id':'desk','position':[1200,800]}],'edges':[['start','junction'],['junction','desk']]}
    a=m['actors'][0];clip=a['clips']['idle']
    m['actors'].append(dict(id='art-fixture',role='pixel-art',name='Art fixture',position=[900,680],anchor=[64,128],scale=1,z=100,depth='feet',home='start',destinations={'working':'desk'},speed=600,clips={'idle':clip,'walk':clip,'working':clip},portraits={'neutral':'portrait'}))
    m['actors'].append(dict(id='companion',name='Companion fixture',position=[650,720],anchor=[64,128],scale=1,z=120,clips={'idle':clip},portraits={'neutral':'portrait'}))
    # Isolated input diagnostic: transparent 16-pixel margins on both atlas cells,
    # a small opaque foreground rectangle with no hotspot, no production assets.
    crew=png(256,128,lambda x,y:b'\x44\x66\x77\xff' if 16<=x%128<112 and 16<=y<112 else b'\x00\x00\x00\x00')
    (root/'crew.png').write_bytes(crew)
    next(a for a in m['assets'] if a['id']=='crew')['sha256']=hashlib.sha256(crew).hexdigest()
    mask=png(30,30);(root/'test-mask.png').write_bytes(mask)
    m['assets'].append(dict(id='test-mask',path='test-mask.png',size=[30,30],sha256=hashlib.sha256(mask).hexdigest(),filter='nearest',license='test-only synthetic data',provenance='input diagnostic fixture'))
    m['layers'].append(dict(asset='test-mask',rect=[626,674,30,30],z=121))
    # Synthetic shadow fixture: visible below the moving actor, separate from all art.
    shadow=png(48,12,lambda x,y:b'\x10\x20\x30\xff');(root/'test-shadow.png').write_bytes(shadow)
    m['assets'].append(dict(id='test-shadow',path='test-shadow.png',size=[48,12],sha256=hashlib.sha256(shadow).hexdigest(),filter='nearest',license='test-only synthetic data',provenance='shadow following diagnostic'))
    m['actors'][1]['contact_shadow']=dict(asset='test-shadow',anchor=[24,6],offset=[0,5])
    (root/'scene.json').write_text(json.dumps(m))
    return m

class SceneTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=fixture(self.root)
 def tearDown(self):self.tmp.cleanup()
 def write(self): (self.root/'scene.json').write_text(json.dumps(self.m))
 def test_native_size_and_variable_frame(self):
  s=ScenePack(self.root);self.assertEqual(s.public['size'],[1600,900]);self.assertEqual(s.public['actors'][0]['clips']['idle']['frames'][0]['rect'],[0,0,128,128]);self.assertEqual(s.project,'flyingdurian/Monolith-Studio');self.assertNotIn('path',s.public['assets'][0]);self.assertEqual(len(s.files),3)
 def test_walk_stride(self):
  a=self.m['actors'][0];a['clips']['walk']={**a['clips']['idle'],'stride':80};self.write();self.assertEqual(ScenePack(self.root).public['actors'][0]['clips']['walk']['stride'],80)
  a['clips']['walk']['stride']=0;self.write();self.assertRaises(ValueError,ScenePack,self.root)
  a['clips']['walk']['stride']=80;a['clips']['walk']['loop']=False;self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_contact_shadow(self):
  self.m['version']='1.1';a=self.m['actors'][0];a['depth']='feet';b=png(128,40);(self.root/'contact.png').write_bytes(b)
  asset=dict(id='contact',path='contact.png',size=[128,40],sha256=hashlib.sha256(b).hexdigest(),filter='linear',license='synthetic fixture',provenance='test');self.m['assets'].append(asset)
  a['contact_shadow']=dict(asset='contact',anchor=[64,20],offset=[0,0]);self.write();self.assertEqual(ScenePack(self.root).public['actors'][0]['contact_shadow']['asset'],'contact')
  self.m['layers'].append(dict(asset='contact',rect=[0,0,128,40],z=0));self.write();self.assertRaises(ValueError,ScenePack,self.root)
  alias={**asset,'id':'contact-alias'};self.m['assets'].append(alias);self.m['layers'][-1]['asset']='contact-alias';self.write();self.assertRaises(ValueError,ScenePack,self.root)
  self.m['layers'].pop();a['contact_shadow']['anchor']=[129,20];self.write();self.assertRaises(ValueError,ScenePack,self.root)
  a['contact_shadow']['anchor']=[64,20];a['depth']='fixed';self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_hash(self):
  self.m['assets'][0]['sha256']='0'*64;self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_path_escape(self):
  self.m['assets'][0]['path']='../secret.png';self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_invalid_frame(self):
  self.m['actors'][0]['clips']['idle']['frames'][0]['rect']=[200,0,128,128];self.write();self.assertRaises(ValueError,ScenePack,self.root)
 def test_anchor(self):
  self.m['actors'][0]['anchor']=[64,200];self.write();self.assertRaises(ValueError,ScenePack,self.root)
if __name__=='__main__':unittest.main()
