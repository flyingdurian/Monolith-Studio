import unittest,tempfile,json,hashlib
from pathlib import Path
from run_review import verify
class ReviewBundleTests(unittest.TestCase):
    def test_integrity_and_unlisted_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={}
            for name in ('pilot/launch.py','headquarters/scene.json','run_review.py'):
                p=root/name;p.parent.mkdir(exist_ok=True);b=b'test-only';p.write_bytes(b);files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',source_revision='a'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',offline=True,production_navigation=False,files=files);(root/'bundle.json').write_text(json.dumps(m));self.assertEqual(verify(root),m)
            (root/'pilot/extra.py').write_text('unlisted');self.assertRaises(ValueError,verify,root);(root/'pilot/extra.py').unlink()
            (root/'pilot/launch.py').write_text('tampered');self.assertRaises(ValueError,verify,root)
    def test_verified_identity_exact_manifest_and_revision(self):
        from run_review import verified_identity
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={}
            for name in ('pilot/launch.py','headquarters/scene.json','run_review.py'):
                p=root/name;p.parent.mkdir(exist_ok=True);b=b'test';p.write_bytes(b);files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',source_revision='b'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',offline=True,production_navigation=False,files=files)
            raw=json.dumps(m).encode();(root/'bundle.json').write_bytes(raw)
            _,identity=verified_identity(root);self.assertEqual(identity['manifest_sha256'],hashlib.sha256(raw).hexdigest());self.assertEqual(identity['source_revision'],'b'*40);self.assertEqual(identity['verified_files'],3);self.assertEqual(identity['mode'],'verified-offline-package')
            for key,value in [('source_revision','invented'),('project','other/repo')]:
                (root/'bundle.json').write_text(json.dumps(dict(m,**{key:value})));self.assertRaises(ValueError,verified_identity,root)
    def test_packaged_launch_rechecks_configuration_and_integrity(self):
        from launch import verified_release
        from unittest.mock import patch
        from types import SimpleNamespace
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={};(root/'pilot').mkdir();(root/'headquarters').mkdir()
            shutil.copyfile(Path(__file__).with_name('run_review.py'),root/'run_review.py')
            (root/'pilot/launch.py').write_bytes(b'test-runtime');(root/'headquarters/scene.json').write_bytes(b'test-scene')
            for name in ('pilot/launch.py','headquarters/scene.json','run_review.py'):
                b=(root/name).read_bytes();files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',source_revision='b'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',offline=True,production_navigation=False,files=files)
            (root/'bundle.json').write_text(json.dumps(m));args=SimpleNamespace(review_bundle=True,offline=True,registered_review=False,art_store=None,scene_pack=[root/'headquarters'],atelier_preview=None,initial_project=m['project'])
            with patch('launch.ROOT',root/'pilot'):
                self.assertEqual(verified_release(args)['source_revision'],'b'*40)
                for key,value in [('offline',False),('scene_pack',[root/'wrong']),('atelier_preview',root/'atelier'),('registered_review',True),('initial_project','other/repo')]:
                    other=SimpleNamespace(**dict(vars(args),**{key:value}));self.assertRaises(ValueError,verified_release,other)
                self.assertIsNone(verified_release(SimpleNamespace(review_bundle=False)))
                (root/'pilot/launch.py').write_bytes(b'tampered');self.assertRaisesRegex(ValueError,'integrity mismatch',verified_release,args)
    def test_zip_reproducible_across_file_metadata(self):
        from review_bundle import write_deterministic_zip
        from zipfile import ZipFile
        import os
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);root=parent/'review';root.mkdir();(root/'b').write_bytes(b'fixed'*100);(root/'a').write_bytes(b'first');a=parent/'a.zip';b=parent/'b.zip'
            write_deterministic_zip(root,a)
            os.utime(root/'b',(1700000000,1700000000));(root/'a').chmod(0o700)
            write_deterministic_zip(root,b);self.assertEqual(a.read_bytes(),b.read_bytes())
            with ZipFile(a) as z:
                self.assertEqual(z.namelist(),['review/a','review/b']);self.assertIsNone(z.testzip());self.assertTrue(all(i.date_time==(1980,1,1,0,0,0) and i.external_attr>>16==0o100644 for i in z.infolist()))
    def test_source_ledger_consistency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={};source={'source-r1':'a'*64}
            for name,b in [('pilot/launch.py',b'test'),('headquarters/scene.json',b'test'),('run_review.py',b'test'),('headquarters/review-evidence.json',json.dumps({'source_archives':source}).encode())]:
                p=root/name;p.parent.mkdir(exist_ok=True);p.write_bytes(b);files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',source_revision='a'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',offline=True,production_navigation=False,files=files,source_archives=source)
            (root/'bundle.json').write_text(json.dumps(m));self.assertEqual(verify(root),m)
            m['source_archives']={'source-r1':'b'*64};(root/'bundle.json').write_text(json.dumps(m));self.assertRaisesRegex(ValueError,'ledger mismatch',verify,root)
    def test_archive_rebuild_pin_set_and_temporary_registry(self):
        from review_bundle import build_from_archives, SOURCES, APPROVAL_SOURCE, LEAD_SOURCE, ART_E_SOURCE, MASTER_SOURCE, ART_F_SHA
        from unittest.mock import patch
        with patch('review_bundle.Registry') as registry,patch('review_bundle.build',return_value={'ok':True}) as build:
            self.assertEqual(build_from_archives('/originals','out.zip','a'*40,True,Path('/originals/r6.zip')),{'ok':True})
            calls=registry.return_value.receive.call_args_list
            self.assertEqual([(c.args[0].name,c.args[1]) for c in calls],[(k+'.zip',v) for k,v in {**SOURCES,**APPROVAL_SOURCE,**LEAD_SOURCE,**ART_E_SOURCE,**MASTER_SOURCE}.items()]+[('r6.zip',ART_F_SHA)])
            self.assertFalse(Path(build.call_args.args[0]).exists())
    def test_art_g_opt_in_manifest_and_registry(self):
        from review_bundle import build_from_archives, ART_G_SHA
        from unittest.mock import patch
        from atelier_preview import ART_G_LAYERS
        with patch('review_bundle.Registry') as registry,patch('review_bundle.build',return_value={'ok':True}):
            self.assertEqual(build_from_archives('/originals','out.zip','a'*40,True,Path('/originals/r6.zip'),Path('/originals/r7.zip')),{'ok':True})
            self.assertEqual(registry.return_value.receive.call_args.args,(Path('/originals/r7.zip'),ART_G_SHA))
            self.assertRaisesRegex(ValueError,'requires original ART-F',build_from_archives,'/originals','out.zip','a'*40,True,None,Path('/originals/r7.zip'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={}
            for name in ('pilot/launch.py','headquarters/scene.json','run_review.py','atelier/candidate-floor.png'):
                p=root/name;p.parent.mkdir(exist_ok=True);b=b'test';p.write_bytes(b);files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',source_revision='a'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',production_navigation=False,offline=True,files=files)
            (root/'bundle.json').write_text(json.dumps(m));self.assertRaisesRegex(ValueError,'comparison not enabled',verify,root)
            m['atelier_candidate']=True;(root/'bundle.json').write_text(json.dumps(m));self.assertRaisesRegex(ValueError,'configuration',verify,root)
            m['atelier_preview']=True;m['source_archives']={};(root/'bundle.json').write_text(json.dumps(m));self.assertRaisesRegex(ValueError,'replacement layer pins',verify,root)
    def test_path_escape_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=dict(version='1.0',source_revision='a'*40,project='flyingdurian/Monolith-Studio',creative_status='review-only',offline=True,production_navigation=False,files={'../escape':{},'pilot/launch.py':{},'headquarters/scene.json':{},'run_review.py':{}});(root/'bundle.json').write_text(json.dumps(m));self.assertRaises(ValueError,verify,root)
            m['production_navigation']=True;(root/'bundle.json').write_text(json.dumps(m));self.assertRaises(ValueError,verify,root)
    def test_duplicate_bind_fails_cleanly_before_start(self):
        import socket,launch
        from unittest.mock import patch
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1',0));occupied.listen()
            port=occupied.getsockname()[1]
            with patch('launch.PORT',port):
                with self.assertRaises(SystemExit) as caught:launch.bind_server()
                self.assertIn('already in use',str(caught.exception))
                self.assertIn('No second instance',str(caught.exception))
    def test_default_project_and_unscoped_review_recovery(self):
        from test_reset import Reset,MONOLITH,PILOT
        from launch import create_app
        t=Reset();t.setUp()
        try:
            app=create_app(t.e,offline=True,default_project=MONOLITH)
            def read(scope=''):
                status=[]
                env=dict(PATH_INFO='/api/view',REQUEST_METHOD='GET',HTTP_HOST='127.0.0.1:19001',QUERY_STRING=scope)
                out=json.loads(b''.join(app(env,lambda s,h:status.append(s))));self.assertEqual(status[0],'200 OK');return out['project']['repo']
            self.assertEqual(read(),MONOLITH)
            self.assertEqual(read('project='+PILOT),PILOT)
            self.assertEqual(read(),MONOLITH)
        finally:t.tearDown()
    def test_offline_api(self):
        from test_reset import Reset,MONOLITH
        from launch import create_app
        import io
        t=Reset();t.setUp()
        try:
            calls=[]
            app=create_app(t.e,fetch=lambda *a:calls.append(a),offline=True)
            def req(path,data=None,token=''):
                b=json.dumps(data).encode() if data else b'';status=[]
                env=dict(PATH_INFO=path,REQUEST_METHOD='POST' if data else 'GET',HTTP_HOST='127.0.0.1:19001',HTTP_ORIGIN='http://127.0.0.1:19001',HTTP_X_MONOLITH_TOKEN=token,QUERY_STRING='project=flyingdurian%2FMonolith-Studio',CONTENT_LENGTH=str(len(b)))
                env['wsgi.input']=io.BytesIO(b)
                return status,json.loads(b''.join(app(env,lambda s,h:status.append(s))))
            _,v=req('/api/view');self.assertTrue(v['offline']);self.assertEqual(v['release_identity']['mode'],'unidentified-local-runtime');self.assertIsNone(v['release_identity']['source_revision']);self.assertEqual(v['studio_layout']['configured_workstations'],3)
            status,result=req('/api/sync',{'repo':MONOLITH},v['token']);self.assertEqual(status[0],'400 Bad Request');self.assertIn('Offline',result['error']);self.assertEqual(calls,[])
        finally:t.tearDown()
if __name__=='__main__':unittest.main()
