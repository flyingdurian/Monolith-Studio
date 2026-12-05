"""Synthetic access-policy tests; actual private art is never committed to CI."""
import io, json, tempfile, unittest
from pathlib import Path
from urllib.parse import urlencode
from atelier_preview import AtelierPreview, PROJECT, ROLE, LAYERS, ART_G_LAYERS, ART_G_SHA, extract, verify_layer
from launch import create_app
from coordination import CoordinationStudio, apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith

PILOT = 'flyingdurian/stickman-vancouver'

class AtelierPreviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.engine = CoordinationStudio(Path(self.tmp.name)/'test.sqlite')
        self.addCleanup(self.engine.db.close)
        upgrade(self.engine,json.loads((Path(__file__).parent/'seed.json').read_text()))
        seed_monolith(self.engine)
        apply_reset(self.engine)
        self.preview = AtelierPreview.__new__(AtelierPreview)
        self.preview.files = {k: ('synthetic fixture '+k).encode() for k in LAYERS}
        self.app = create_app(self.engine, offline=True, atelier=self.preview)

    def req(self,path,project=PROJECT):
        status=[]
        env={'REQUEST_METHOD':'GET','PATH_INFO':path,'QUERY_STRING':urlencode({'project':project}),'HTTP_HOST':'127.0.0.1:19001','wsgi.input':io.BytesIO()}
        data=b''.join(self.app(env,lambda s,h:status.append(s)))
        return int(status[0].split()[0]),data

    def test_exact_role_and_project_scope(self):
        code,body=self.req('/api/view');self.assertEqual(code,200)
        v=json.loads(body);before=v['project']['tasks'];a=v['atelier_preview']
        self.assertEqual(a['role'],ROLE);self.assertEqual(a['layers'],list(LAYERS));self.assertFalse(a['production_navigation']);self.assertEqual(a['creative_status'],'review-only');self.assertFalse(v['studio_layout']['physical_layout_verified'])
        self.assertEqual(len(v['project']['roles']),3)
        self.assertEqual(v['studio_layout']['workstation_evidence'],{'pixel-art':'isolated-atelier-proof'});self.assertNotIn(ROLE,v['studio_layout']['illustrated_roles'])
        self.assertEqual(json.loads(self.req('/api/view',PILOT)[1])['studio_layout']['workstation_evidence'],{})
        self.assertIsNone(json.loads(self.req('/api/view',PILOT)[1])['atelier_preview'])
        for k in LAYERS:
            self.assertEqual(self.req('/atelier-assets/'+k),(200,self.preview.files[k]))
            self.assertEqual(self.req('/atelier-assets/'+k,PILOT)[0],404)
        for k in ('unknown','floor/extra','../floor'):
            self.assertEqual(self.req('/atelier-assets/'+k)[0],404)
        self.assertIsNone(self.preview.view({'repo':PROJECT,'roles':{'lead':'Lead'}}))
        self.assertIsNone(self.preview.asset({'repo':PILOT,'roles':{ROLE:'Pixel Art Director'}},'floor'))
        self.assertEqual(json.loads(self.req('/api/view')[1])['project']['tasks'],before)
        self.assertEqual(len(self.engine.get(PROJECT)['roles']),3)

    def test_explicit_candidate_pair_scope_and_no_mutation(self):
        before=json.loads(self.req('/api/view')[1])['project']
        self.preview.files.update({k:('synthetic candidate '+k).encode() for k in ART_G_LAYERS})
        a=json.loads(self.req('/api/view')[1])['atelier_preview']
        self.assertEqual(a['layers'],list(LAYERS));self.assertEqual(a['candidate'],{'id':'art-g-b07-r7','replacements':{'floor':'candidate-floor','trim':'candidate-trim'},'creative_status':'review-only'})
        for k in ART_G_LAYERS:
            self.assertEqual(self.req('/atelier-assets/'+k),(200,self.preview.files[k]));self.assertEqual(self.req('/atelier-assets/'+k,PILOT)[0],404)
        self.assertIsNone(json.loads(self.req('/api/view',PILOT)[1])['atelier_preview'])
        self.assertEqual(json.loads(self.req('/api/view')[1])['project']['tasks'],before['tasks'])
        self.assertEqual(json.loads(self.req('/api/view')[1])['project']['roles'],before['roles'])
        self.assertRaisesRegex(ValueError,'offline review only',create_app,self.engine,atelier=self.preview)
        # A real constructor requires both exact members, and does not accept candidate bytes without opt-in.
        root=Path(self.tmp.name)/'candidate';root.mkdir()
        for k in LAYERS:(root/(k+'.png')).write_bytes(b'fake')
        (root/'candidate-floor.png').write_bytes(b'fake')
        self.assertRaisesRegex(ValueError,'directory required',AtelierPreview,root)
        self.assertRaisesRegex(ValueError,'directory required',AtelierPreview,root,True)
        (root/'candidate-trim.png').write_bytes(b'fake')
        self.assertRaisesRegex(ValueError,'directory required',AtelierPreview,root)
        self.assertRaises(ValueError,AtelierPreview,root,True)
        for k in ART_G_LAYERS:self.assertRaises(ValueError,verify_layer,k,b'fake')

    def test_optional_absent(self):
        self.app=create_app(self.engine,offline=True)
        self.assertIsNone(json.loads(self.req('/api/view')[1])['atelier_preview'])
        self.assertEqual(self.req('/atelier-assets/floor')[0],404)

    def test_private_layer_pin_rejects_corruption(self):
        root=Path(self.tmp.name)/'atelier';root.mkdir()
        with self.assertRaises(ValueError):AtelierPreview(root)
        for k in LAYERS:(root/(k+'.png')).write_bytes(b'fake')
        with self.assertRaises(ValueError):AtelierPreview(root)
        with self.assertRaises(ValueError):verify_layer('floor',b'fake')
        bad=Path(self.tmp.name)/'bad.zip';bad.write_bytes(b'fake')
        target=Path(self.tmp.name)/'unused'
        with self.assertRaises(ValueError):extract(bad,target)
        self.assertFalse(target.exists())

if __name__=='__main__':unittest.main()
