"""Developer-only Pillow coverage checks on synthetic pixels, not artwork."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from environment_pixel_audit import pixel_coverage,review_concept,review_scene
from test_ambient import ambient_fixture


class PixelAudit(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_exact_alpha_and_bbox(self):
        im=Image.new('RGBA',(4,3),(20,30,40,255));im.putpixel((1,1),(20,30,40,0));im.putpixel((3,2),(20,30,40,128));r=pixel_coverage(im)
        self.assertEqual((r['opaque_pixels'],r['fully_transparent_pixels'],r['partially_transparent_pixels']),(10,1,1));self.assertEqual(r['nonopaque_bbox'],[1,1,4,3]);self.assertFalse(r['complete_native_coverage'])
    def test_concept_opaque_black_not_an_aesthetic_pass(self):
        p=self.root/'concept.png';Image.new('RGB',(320,320),(0,0,0)).save(p);r,_=review_concept(p)
        self.assertTrue(r['structural_pass']);self.assertFalse(r['creative_acceptance']);self.assertTrue(r['visual_review_required'])
    def test_concept_transparency(self):
        p=self.root/'concept.png';Image.new('RGBA',(320,320),(100,50,30,0)).save(p);r,_=review_concept(p);self.assertFalse(r['structural_pass']);self.assertEqual(r['pixel_coverage']['fully_transparent_pixels'],102400)
    def test_actual_assembled_alpha_not_rectangles(self):
        m=ambient_fixture(self.root);p=self.root/'base.png';im=Image.open(p).convert('RGBA');im.paste((0,0,0,0),(80,80,160,160));im.save(p);m['assets'][0]['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();(self.root/'scene.json').write_text(json.dumps(m));r,_=review_scene(self.root)
        self.assertTrue(r['geometry']['layout_preflight_pass']);self.assertFalse(r['structural_pass']);self.assertEqual(r['pixel_coverage']['fully_transparent_pixels'],6400) # ambient excluded
        # Independent painted foreground can legitimately complete clean base holes.
        cover=self.root/'cover.png';Image.new('RGBA',(80,80),(80,50,30,255)).save(cover);m['assets'].append(dict(id='cover',path='cover.png',sha256=hashlib.sha256(cover.read_bytes()).hexdigest(),size=[80,80],filter='nearest',license='synthetic',provenance='test'));m['layers'].append(dict(asset='cover',rect=[80,80,80,80],z=3));(self.root/'scene.json').write_text(json.dumps(m));r,_=review_scene(self.root);self.assertTrue(r['structural_pass']);self.assertEqual(r['pixel_coverage']['fully_transparent_pixels'],0);self.assertFalse(r['creative_acceptance'])

if __name__=='__main__':unittest.main()
