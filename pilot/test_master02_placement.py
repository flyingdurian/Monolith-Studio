import unittest,tempfile
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from unittest.mock import patch
from PIL import Image
import master02_placement as p
from master02 import digest

class Placement(unittest.TestCase):
    def test_exact_scope_and_no_role_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'reference.zip';assets={}
            with ZipFile(path,'w') as z:
                for key,(name,_,size,kind) in p.ASSETS.items():
                    im=Image.new('RGBA' if kind==6 else 'RGB',size,(20,40,60,128) if kind==6 else (20,40,60))
                    out=BytesIO();im.save(out,format='PNG');raw=out.getvalue();z.writestr(name,raw);assets[key]=(name,digest(raw),size,kind)
                for i in range(11):z.writestr('unserved-'+str(i),b'not exposed')
            with patch.multiple(p,ARCHIVE_SHA=digest(path.read_bytes()),ASSETS=assets):
                r=p.Placement02Review(path);v=r.view(p.PROJECT)
                self.assertEqual(v['placement']['rect'],[1295,574,270,150])
                self.assertFalse(v['placement']['role_binding'])
                self.assertIsNone(v['slice'])
                self.assertNotIn('seated',v)
                self.assertIsNone(r.view('other/repo'))
                self.assertIsNone(r.asset('other/repo','placement-focused'))
                self.assertIsNone(r.asset(p.PROJECT,'seated-state-neutral'))
                self.assertIsNone(r.asset(p.PROJECT,'unserved-1'))
                self.assertEqual(digest(r.asset(p.PROJECT,'placement-focused')),assets['placement-focused'][1])
                v['placement']['rect'][0]=0
                self.assertEqual(r.view(p.PROJECT)['placement']['rect'][0],1295)
                path.write_bytes(b'wrong')
                with self.assertRaises(ValueError):p.Placement02Review(path)
if __name__=='__main__':unittest.main()
