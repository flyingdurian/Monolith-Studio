"""Synthetic stage pack structural validation and exact binding."""
import tempfile,unittest,json
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from unittest.mock import patch
from PIL import Image
import master03_stage as s

class Stage(unittest.TestCase):
    def test_stage_contract_and_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'stage.zip';payload={}
            def asset(name,size,c):
                im=Image.new('RGBA',size,c);out=BytesIO();im.save(out,format='PNG');raw=out.getvalue();payload[name]=raw;return dict(file=name,sha256=s.digest(raw))
            neutral=asset('neutral.png',(180,123),(80,30,40,255));focused=asset('focused.png',(180,123),(90,30,40,255))
            m=dict(version='master-03-stage-1',project=s.PROJECT,source_sha256=s.MASTER_SHA,bays={})
            for i,bay in enumerate(s.ALL_BAYS):
                m['bays'][bay]=dict(room=None,role=None,character=None,rect=[i*30,0,30,20],label=[0,0,30,5],insert=None,states={},screens=[])
            m['bays']['lower-2']=dict(room='office-2',role='art',character=s.CHARACTER,rect=s.RECT,label=[0,0,260,20],insert=s.INSERT,states=dict(neutral=neutral,focused=focused),screens=[])
            def save():
                with ZipFile(path,'w') as z:
                    z.writestr('stage.json',json.dumps(m))
                    for k,v in payload.items():z.writestr(k,v)
                return s.digest(path.read_bytes())
            pins={**s.ASSETS,'seated-state-neutral':('',neutral['sha256'],(),6),'seated-state-focused':('',focused['sha256'],(),6)}
            with patch.object(s,'ASSETS',pins):
                files,stage=s.load_stage(path,save())
                self.assertEqual(len(stage['bays']),12)
                self.assertEqual(len(files),2)
                b=stage['bays']['lower-2']
                d=dict(project=s.PROJECT,master02=dict(version='master-03',source_sha256=s.MASTER_SHA,bays={'lower-2':'office-2'}),rooms=[dict(id='office-2',roles=['art'])])
                self.assertTrue(s.stage_binding('lower-2',b,d))
                self.assertFalse(s.stage_binding('lower-2',b,{**d,'project':'other/repo'}))
                self.assertFalse(s.stage_binding('lower-2',b,{**d,'rooms':[dict(id='office-2',roles=['lead'])]}))
                with self.assertRaises(ValueError):s.load_stage(path,'0'*64)
                m['bays']['lower-2']['label']=[35,28,180,123]
                with self.assertRaises(ValueError):s.load_stage(path,save())
if __name__=='__main__':unittest.main()
