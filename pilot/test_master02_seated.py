import tempfile,unittest,json,hashlib
from pathlib import Path
from test_scene import png
from master02 import PROJECT,SOURCE_SHA
from master02_seated import load_seated,binding_matches,FIRST_RECT
from unittest.mock import patch

def fixture(root):
    # Synthetic PNGs only. This verifies the contract, not character authorship.
    from PIL import Image
    def write(name,mode,size,pixel):
        p=root/(name+'.png');im=Image.new(mode,size,pixel)
        if mode=='RGBA':im.putpixel((0,0),(0,0,0,0))
        im.save(p);return {'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    m=dict(version='master-02-seated-1',project=PROJECT,source_sha256=SOURCE_SHA,bay='lower-2',room='office-2',role='art',character='art-test',rect=FIRST_RECT,insert=[90,45,90,125],seat=[135,148],occlusion='pre-resolved',empty=write('empty','RGB',(280,188),(20,40,60)),screens=[dict(rect=[20,60,60,40],asset=write('screen-1','RGBA',(60,40),(10,20,30,255))),dict(rect=[160,60,60,40],asset=write('screen-2','RGBA',(60,40),(11,21,31,255)))],states={'neutral':write('neutral','RGBA',(90,125),(100,30,40,255)),'focused':write('focused','RGBA',(90,125),(101,30,40,255))})
    def save():
        path=root/'manifest.json';path.write_text(json.dumps(m));return path,hashlib.sha256(path.read_bytes()).hexdigest()
    return m,save
class Seated(unittest.TestCase):
    def test_scope_combined_order_and_rejections(self):
        from master02_seated import compose_native
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m,save=fixture(root);path,sha=save()
            files,p=load_seated(path,sha)
            self.assertEqual(len(files),5)
            self.assertNotIn('chair',p)
            self.assertEqual(compose_native(files,p,'focused').getpixel((92,47)),(101,30,40,255))
            self.assertEqual(compose_native(files,p,None).getpixel((21,61)),(10,20,30,255))
            self.assertEqual(compose_native(files,p,None,False).getpixel((21,61)),(20,40,60,255))
            d=dict(project=PROJECT,master02=dict(source_sha256=SOURCE_SHA,bays={'lower-2':'office-2'}),rooms=[dict(id='office-2',kind='agent-office',roles=['art'])])
            self.assertTrue(binding_matches(p,d))
            self.assertFalse(binding_matches(p,{**d,'project':'another/repo'}))
            self.assertFalse(binding_matches(p,{**d,'rooms':[dict(id='office-2',kind='agent-office',roles=[])]}))
            self.assertFalse(binding_matches(p,{**d,'master02':dict(source_sha256=SOURCE_SHA,bays={'lower-2':None})}))
            with self.assertRaises(ValueError):load_seated(path,'0'*64)
            for key,value in [('rect',[446,550,280,188]),('occlusion','runtime-chair'),('states',{'focused':m['states']['focused']}),('role','')]:
                old=m[key];m[key]=value
                with self.subTest(key=key),self.assertRaises(ValueError):load_seated(*save())
                m[key]=old
            (root/'neutral.png').write_bytes(b'broken')
            with self.assertRaises(ValueError):load_seated(*save())
    def test_runtime_pack_binding(self):
        from master02 import Master02Review
        from test_master02_pixels import write_fixture
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,_,sha,rgb=write_fixture(root)
            sub=root/'seated';sub.mkdir();m,save=fixture(sub);m['source_sha256']=sha
            path,pin=save()
            with patch('master02.SOURCE_SHA',sha),patch('master02_seated.SOURCE_SHA',sha),patch.dict('sys.modules',{'PIL':None}):
                review=Master02Review(source,seated=path,seated_sha=pin)
                d=dict(project=PROJECT,master02=dict(source_sha256=sha,bays={'lower-2':'office-2'}),rooms=[dict(id='office-2',kind='agent-office',roles=['art'])])
                self.assertIn('seated',review.view(PROJECT,d))
                self.assertNotIn('seated',review.view(PROJECT))
                self.assertIsNone(review.asset(PROJECT,'seated-state-neutral'))
                self.assertIsNone(review.asset('other/repo','seated-state-neutral',d))
                self.assertEqual(review.asset(PROJECT,'seated-state-neutral',d),(sub/'neutral.png').read_bytes())
if __name__=='__main__':unittest.main()
