"""Synthetic archive contract and directory version/binding tests."""
import tempfile,unittest,json
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from unittest.mock import patch
from PIL import Image
import master03_review as m

def fixture(root):
    root.mkdir(parents=True,exist_ok=True);path=root/'master03.zip';assets={};payload={}
    for i,(key,(name,_,size,kind)) in enumerate(m.ASSETS.items()):
        im=Image.new('RGB' if kind==2 else 'RGBA',size,(20+i,40,60) if kind==2 else (80+i,50,30,255))
        if kind==6:im.putpixel((0,0),(0,0,0,0))
        out=BytesIO();im.save(out,format='PNG');raw=out.getvalue()
        payload[name]=raw;assets[key]=(name,m.digest(raw),size,kind)
    with patch.multiple(m,ASSETS=assets,MASTER_SHA=assets['approved-base'][1]):
        raw=json.dumps(m.expected_manifest()).encode()
        with ZipFile(path,'w') as z:
            for name,data in payload.items():z.writestr(name,data)
            z.writestr('manifest.json',raw)
            for i in range(19):z.writestr('unserved-'+str(i),b'not runtime')
        with patch.multiple(m,ARCHIVE_SHA=m.digest(path.read_bytes()),MANIFEST_SHA=m.digest(raw)):
            r=m.Master03Review(path)
    return r

class Master03(unittest.TestCase):
    def test_binding_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=fixture(Path(tmp))
            d=dict(project=m.PROJECT,master02=dict(version='master-02',source_sha256=m.SOURCE_SHA,bays={'lower-2':'office-2'}),rooms=[dict(id='office-2',kind='agent-office',roles=['art'])])
            with patch.object(m,'MASTER_SHA',r.public['source_sha256']):
                visual=r.project_directory(d)
                self.assertEqual(d['master02']['version'],'master-02')
                self.assertEqual(visual['master02']['version'],'master-03')
                self.assertEqual(visual['master02']['bays'],d['master02']['bays'])
                self.assertIn('seated',r.view(m.PROJECT,visual))
                self.assertNotIn('seated',r.view(m.PROJECT,d))
                self.assertIsNone(r.asset(m.PROJECT,'seated-state-focused',d))
                self.assertIsNone(r.asset('other/repo','seated-state-focused',visual))
                self.assertIsNone(r.asset(m.PROJECT,'seated-state-blocked',visual))
                self.assertIsNotNone(r.asset(m.PROJECT,'seated-state-focused',visual))
                self.assertIsNone(r.asset(m.PROJECT,'unserved-1',visual))
                visual['rooms'][0]['roles']=['lead']
                self.assertNotIn('seated',r.view(m.PROJECT,visual))
                self.assertIsNone(r.asset(m.PROJECT,'seated-state-focused',visual))
                self.assertEqual(set(r.files),set(m.ASSETS))
            with self.assertRaises(ValueError):m.Master03Review(Path(tmp)/'master03.zip')
if __name__=='__main__':unittest.main()
