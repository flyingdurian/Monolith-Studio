"""Hosted boundary and durable restart checks against real coordination API.
The local transactional store is a test double, not a deployment.
"""
import base64,io,json,sqlite3,tempfile,unittest
from pathlib import Path
from hosted_runtime import HostedApplication,ScopedGitHub,PostgresStore,export_snapshot,restore_snapshot
from launch import create_app
from coordination import CoordinationStudio
from engine import NOW

A='test/studio'
B='test/other'
ORIGIN='https://private-test.example'
SECRET='test-only-0123456789abcdefghijklmnopqrstuv'
class TransactionFixture:
    def __init__(self,path):self.path=path;self.calls=0
    def transact(self,operation):
        self.calls+=1
        db=sqlite3.connect(self.path)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, snapshot BLOB)')
                db.execute('INSERT OR IGNORE INTO state(id) VALUES (1)')
                before=db.execute('SELECT snapshot FROM state WHERE id=1').fetchone()[0]
                after,response=operation(before)
                if after is not None:db.execute('UPDATE state SET snapshot=? WHERE id=1',(after,))
            return response
        finally:db.close()

def seed(e):
    for repo in (A,B):
        e.seed(dict(repo=repo,name=repo,roles={'director':'Director','lead':'Lead','art':'Artist'},tasks=[],records=[],captured=NOW(),source='synthetic hosted test only',build='Unknown',rules='test'))

class Hosted(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=TransactionFixture(Path(self.tmp.name)/'remote-fixture.sqlite')
        self.app=self.make()
    def tearDown(self):self.tmp.cleanup()
    def make(self):
        return HostedApplication(ORIGIN,SECRET,[A,B],self.store,seed,lambda e,o,n:create_app(e,offline=True,default_project=A,hosted_origin=o,request_nonce=n))
    def req(self,path,repo=A,data=None,auth=True,origin=ORIGIN,nonce=None,host='private-test.example',scheme='https'):
        from urllib.parse import urlencode
        raw=json.dumps(data).encode() if data is not None else b''
        response=[];env=dict(PATH_INFO=path,REQUEST_METHOD='POST' if data is not None else 'GET',HTTP_HOST=host,QUERY_STRING=urlencode({'project':repo}) if repo else '',HTTP_AUTHORIZATION='Basic '+base64.b64encode(('director:'+SECRET).encode()).decode() if auth else '',HTTP_ORIGIN=origin,HTTP_X_MONOLITH_TOKEN=nonce or '',CONTENT_LENGTH=str(len(raw)))
        env['wsgi.url_scheme']=scheme;env['wsgi.input']=io.BytesIO(raw)
        b=b''.join(self.app(env,lambda status,headers:response.append((status,dict(headers)))))
        status,headers=response[0];return int(status[:3]),json.loads(b) if headers['Content-Type']=='application/json' else b,headers
    def test_auth_scope_and_restart(self):
        for path in ('/','/api/view','/master02-assets/approved-base','/office.js'):
            self.assertEqual(self.req(path,auth=False)[0],401)
        self.assertEqual(self.req('/api/view',host='evil.example')[0],403)
        self.assertEqual(self.req('/api/view',scheme='http')[0],403)
        self.assertEqual(self.req('/api/view','other/repo')[0],403)
        self.assertEqual(self.store.calls,0)
        code,view,headers=self.req('/api/view');self.assertEqual(code,200)
        self.assertEqual(headers['Cache-Control'],'no-store, private')
        token=view['token'];other=self.req('/api/view',B)[1]['project']
        task=dict(repo=A,op='task',id='TEST-1',role='art',title='Hosted fixture',deps=[])
        for opts in ({'nonce':'wrong'},{'origin':'https://evil.example','nonce':token},{'repo':None,'nonce':token},{'repo':B,'nonce':token}):
            self.assertIn(self.req('/api/action',data=task,**opts)[0],(400,403))
        self.assertEqual(self.req('/api/action',data=task,nonce=token)[0],200)
        self.assertNotEqual(self.req('/api/action',data=task,nonce=token)[0],200)
        receipt=dict(repo=A,op='director_dispatch_receipt',role='art',prompt='Synthetic receipt only')
        self.assertEqual(self.req('/api/action',data=receipt,nonce=token)[0],200)
        self.assertEqual(self.req('/api/action',data=receipt,nonce=token)[0],200)
        self.app=self.make()
        view=self.req('/api/view')[1]
        self.assertEqual(view['token'],token)
        self.assertEqual([t['id'] for t in view['project']['tasks']],['TEST-1'])
        self.assertEqual(len(view['project']['director_dispatch_receipts']),1)
        self.assertEqual(view['project']['tasks'][0]['state'],'ready')
        self.assertEqual(self.req('/api/view',B)[1]['project'],other)
        self.assertEqual(self.req('/api/action',data=dict(repo=A,op='create_project'),nonce=token)[0],400)
    def test_github_read_allowlist_and_error_redaction(self):
        calls=[]
        def fetch(repo,path):
            calls.append((repo,path))
            if path=='issues/2':raise RuntimeError('sensitive upstream details')
            return []
        scoped=ScopedGitHub([A],fetch)
        self.assertEqual(scoped(A,'issues?state=all&per_page=100'),[])
        for repo,path in [(B,'issues/1'),(A,'../../user'),(A,'issues/0')]:
            with self.assertRaises(ValueError):scoped(repo,path)
        with self.assertRaisesRegex(ValueError,'GitHub refresh failed'):scoped(A,'issues/2')
        self.assertEqual(len(calls),2)
    def test_store_failure_returns_no_success(self):
        def fail(operation):raise RuntimeError('private dsn')
        self.store.transact=fail
        code,value,_=self.req('/api/view')
        self.assertEqual(code,503);self.assertNotIn('dsn',str(value))
    def test_postgres_explicit_ca_and_no_tls_downgrade(self):
        from unittest.mock import patch,Mock
        from hosted_runtime import postgres_store
        from types import SimpleNamespace
        ca=Path(self.tmp.name)/'fixture-ca.pem';ca.write_text('fixture only')
        driver=SimpleNamespace(connect=Mock(return_value='fixture-connection'))
        dsn='postgresql://example.invalid/fixture?sslmode=disable'
        with patch.dict('sys.modules',{'psycopg':driver,'certifi':SimpleNamespace(where=lambda:str(ca))}):
            store=postgres_store(dsn)
            self.assertEqual(store.connect(),'fixture-connection')
            driver.connect.assert_called_once_with(dsn,connect_timeout=5,sslmode='verify-full',sslrootcert=str(ca))
        with patch.dict('sys.modules',{'psycopg':driver,'certifi':SimpleNamespace(where=lambda:str(ca)+'.missing')}):
            with self.assertRaisesRegex(ValueError,'TLS root bundle unavailable'):postgres_store(dsn)
if __name__=='__main__':unittest.main()
