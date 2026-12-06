"""Synthetic pixel-order tests only; private approved master remains local."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import master02

class Master02Pixels(unittest.TestCase):
    def test_native_layer_composition_and_rejections(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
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

if __name__=='__main__':unittest.main()
