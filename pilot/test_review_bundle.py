import unittest,tempfile,json,hashlib
from pathlib import Path
from run_review import verify
class ReviewBundleTests(unittest.TestCase):
    def test_integrity_and_unlisted_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);files={}
            for name in ('pilot/launch.py','headquarters/scene.json','run_review.py'):
                p=root/name;p.parent.mkdir(exist_ok=True);b=b'test-only';p.write_bytes(b);files[name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
            m=dict(version='1.0',creative_status='review-only',offline=True,production_navigation=False,files=files);(root/'bundle.json').write_text(json.dumps(m));self.assertEqual(verify(root),m)
            (root/'pilot/extra.py').write_text('unlisted');self.assertRaises(ValueError,verify,root);(root/'pilot/extra.py').unlink()
            (root/'pilot/launch.py').write_text('tampered');self.assertRaises(ValueError,verify,root)
    def test_path_escape_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=dict(version='1.0',creative_status='review-only',offline=True,production_navigation=False,files={'../escape':{},'pilot/launch.py':{},'headquarters/scene.json':{},'run_review.py':{}});(root/'bundle.json').write_text(json.dumps(m));self.assertRaises(ValueError,verify,root)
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
            _,v=req('/api/view');self.assertTrue(v['offline']);self.assertEqual(v['studio_layout']['configured_workstations'],3)
            status,result=req('/api/sync',{'repo':MONOLITH},v['token']);self.assertEqual(status[0],'400 Bad Request');self.assertIn('Offline',result['error']);self.assertEqual(calls,[])
        finally:t.tearDown()
if __name__=='__main__':unittest.main()
