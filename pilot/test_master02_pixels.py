"""Synthetic pixel-order tests only; private approved master remains local."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import master02

def write_fixture(root):
    """Synthetic source and slice; test-only pin override."""
    root.mkdir(parents=True,exist_ok=True)
    clean=Image.new('RGB',(280,188),(20,40,60))
    glass=Image.new('RGBA',(280,188))
    glass.putpixel((10,100),(200,200,200,128))
    glass.putpixel((11,100),(200,200,200,128))
    front=Image.new('RGBA',(280,188))
    front.putpixel((11,100),(220,80,20,255))
    chair=Image.new('RGBA',(30,30))
    chair.putpixel((0,0),(0,0,255,255))
    chair.putpixel((1,0),(0,0,255,255))
    s1=Image.new('RGBA',(20,10),(15,25,35,255))
    s2=Image.new('RGBA',(20,10),(25,35,45,255))
    images={'clean':clean,'glass':glass,'foreground':front,'chair':chair,'screen-1':s1,'screen-2':s2}
    assets={}
    for name,im in images.items():
        path=root/(name+'.png');im.save(path)
        assets[name]={'file':path.name,'sha256':master02.digest(path.read_bytes())}
    empty=Image.alpha_composite(Image.alpha_composite(clean.convert('RGBA'),glass),front).convert('RGB')
    source=Image.new('RGB',master02.SIZE,(12,14,16))
    source.paste(empty,(145,550));source_path=root/'source.png';source.save(source_path)
    sha=master02.digest(source_path.read_bytes());rgb=master02.digest(source.tobytes())
    manifest=dict(version='master-02-slice-1',source_sha256=sha,bay='lower-1',rect=[145,550,280,188],
                  seat=[15,110],insert=[10,100,30,30],label=[10,10,60,10],
                  screens=[[60,40,20,10],[90,40,20,10]],assets=assets)
    manifest_path=root/'slice.json'
    manifest_path.write_text(json.dumps(manifest),encoding='utf-8')
    return source_path,manifest_path,sha,rgb

def review_fixture(root):
    source,manifest,sha,rgb=write_fixture(root)
    with patch.multiple(master02,SOURCE_SHA=sha,SOURCE_RGB_SHA=rgb):
        return master02.Master02Review(source,manifest)

class Master02Pixels(unittest.TestCase):
    def test_native_layer_composition_and_rejections(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            source_path,manifest_path,sha,rgb=write_fixture(root)
            manifest=json.loads(manifest_path.read_text())
            with patch.multiple(master02,SOURCE_SHA=sha,SOURCE_RGB_SHA=rgb):
                result=master02.validate_slice(root,manifest,source_path)
                self.assertEqual(result['changed_pixels'],0)
                self.assertIsNone(result['difference_bounds'])
                actor=Image.new('RGBA',(30,30));actor.putpixel((0,0),(0,255,0,255))
                proof=master02.occupied_preview(result,manifest['insert'],actor)
                self.assertEqual(proof.getpixel((10,100)),(100,227,100,255))
                self.assertEqual(proof.getpixel((11,100)),(220,80,20,255))
                self.assertEqual(proof.getpixel((60,40)),(15,25,35,255))
                self.assertEqual(master02.occupied_preview(result,manifest['insert'],neutral_monitors=False).getpixel((60,40)),(20,40,60,255))
                for key,value in [('rect',[144,550,280,188]),('seat',[0,0]),('label',[60,40,20,10]),('source_sha256','0'*64)]:
                    with self.subTest(key=key),self.assertRaises(ValueError):
                        master02.validate_slice(root,{**manifest,key:value},source_path)
                (root/'glass.png').write_bytes(b'invalid')
                with self.assertRaises(ValueError):master02.validate_slice(root,manifest,source_path)

    def test_review_scope_and_pinned_bytes(self):
        from io import BytesIO
        import test_reset
        from launch import create_app
        from test_session_scope import Scope
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            source,manifest,sha,rgb=write_fixture(root)
            with patch.multiple(master02,SOURCE_SHA=sha,SOURCE_RGB_SHA=rgb):
                review=master02.Master02Review(source,manifest)
                with patch.dict('sys.modules',{'PIL':None}):
                    base_only=master02.Master02Review(source)
                self.assertIsNone(base_only.view(master02.PROJECT)['slice'])
                self.assertEqual(review.asset(master02.PROJECT,'approved-base'),source.read_bytes())
                self.assertIsNone(review.asset('other/project','approved-base'))
                self.assertIsNone(review.view('other/project'))
                view=review.view(master02.PROJECT)
                view['slice']['rect'][0]=0
                self.assertEqual(review.view(master02.PROJECT)['slice']['rect'],[145,550,280,188])
                self.assertEqual(len(review.files),9)
                with Image.open(BytesIO(review.files['slice-chair'])) as im:
                    self.assertEqual(im.getpixel((11,100)),(220,80,20,255))
                    self.assertEqual(im.getpixel((60,40)),(15,25,35,255))
                (root/'glass.png').write_bytes(b'corrupt')
                with self.assertRaises(ValueError):master02.Master02Review(source,manifest)
                source.write_bytes(b'bad source')
                with self.assertRaises(ValueError):master02.Master02Review(source)
            reset=test_reset.Reset();reset.setUp()
            try:
                from direction_c import apply_direction_c
                apply_direction_c(reset.e)
                with self.assertRaises(ValueError):create_app(reset.e,master02_review=review)
                self.app=create_app(reset.e,offline=True,master02_review=review)
                req=lambda *a,**kw:Scope.req(self,*a,**kw)
                p,m=test_reset.PILOT,test_reset.MONOLITH
                self.assertEqual(req('/api/view',p)[1]['master02_review']['project'],p)
                self.assertIsNone(req('/api/view',m)[1]['master02_review'])
                for key,data in review.files.items():
                    url='/master02-assets/'+key
                    self.assertEqual(req(url,p),(200,data))
                    self.assertEqual(req(url,m)[0],404)
                    self.assertEqual(req(url)[0],404)
                self.assertEqual(req('/master02-assets/unknown',p)[0],404)
            finally:reset.tearDown()

    def test_prepared_layer_transport_is_exact_and_stdlib_only(self):
        import master02_layer01 as prepared
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,manifest,sha,rgb=write_fixture(root)
            with patch.multiple(master02,SOURCE_SHA=sha,SOURCE_RGB_SHA=rgb):
                result=master02.validate_slice(root,json.loads(manifest.read_text()),source)
                result['empty'].save(root/'empty.png')
                master02.occupied_preview(result,[10,100,30,30]).convert('RGB').save(root/'chair-only.png')
                (root/'manifest.json').write_bytes(manifest.read_bytes())
                proofs={key:(name,master02.digest((root/name).read_bytes())) for key,name in [('empty','empty.png'),('chair','chair-only.png')]}
                with patch.multiple(prepared,SOURCE_SHA=sha,MANIFEST_SHA=master02.digest(manifest.read_bytes()),PROOFS=proofs),patch.dict('sys.modules',{'PIL':None}):
                    review=master02.Master02Review(source,layer01=root)
                    self.assertEqual(review.view(master02.PROJECT)['slice']['delivery_sha256'],prepared.DELIVERY_SHA)
                    self.assertEqual(len(review.files),9)
                    self.assertEqual(review.asset(master02.PROJECT,'slice-glass'),(root/'glass.png').read_bytes())
                    self.assertIsNone(review.asset('other/project','slice-glass'))
                    with self.assertRaises(ValueError):master02.Master02Review(source,manifest,root)
                    (root/'glass.png').write_bytes(b'wrong')
                    with self.assertRaises(ValueError):master02.Master02Review(source,layer01=root)

if __name__=='__main__':unittest.main()
