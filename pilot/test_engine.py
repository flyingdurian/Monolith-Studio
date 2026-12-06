from test_clock import fixture_time
import unittest,tempfile,json,io
from pathlib import Path
from engine import Engine,parse_report,NOW
from launch import create_app,ROOT
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'db';self.e=Engine(self.path);self.e.seed(json.loads((ROOT/'seed-m1-test.json').read_text()));self.repo=self.e.list()[0]['repo']
    def tearDown(self):self.e.db.close();self.tmp.cleanup()
    def op(self,**kw):self.e.action(self.repo,kw)
    def t(self,id):return next(x for x in self.e.view(self.repo)['tasks'] if x['id']==id)
    def test_persist(self):
        self.op(op='chat',role='art',url='https://chatgpt.com/c/test');self.op(op='refresh',id='ART-005',note='Confirmed');self.op(op='transition',id='ART-005',state='submitted',note='Director pasted prompt');e=Engine(self.path);self.assertEqual(e.view(self.repo)['chats']['art'],'https://chatgpt.com/c/test');self.assertEqual(next(x for x in e.view(self.repo)['tasks'] if x['id']=='ART-005')['state'],'submitted');e.db.close()
    def test_dependencies(self):
        self.op(op='transition',id='QA-004',state='ready',note='Ready to review candidate');self.assertFalse(self.t('QA-004')['eligible']);self.op(op='transition',id='ENGINE-008',state='ready',note='Confirmed');self.op(op='transition',id='ENGINE-008',state='submitted',note='Sent');self.op(op='transition',id='ENGINE-008',state='delivered',note='Candidate delivered');self.assertTrue(self.t('QA-004')['eligible'])
    def test_no_skip(self):
        with self.assertRaises(ValueError):self.op(op='transition',id='ART-005',state='accepted',note='bad')
    def test_project_isolation(self):
        self.e.action('test/other',{'op':'create_project','roles':{'lead':'Lead'}});self.assertEqual(self.e.view('test/other')['tasks'],[]);self.assertEqual(len(self.e.view(self.repo)['tasks']),7)
    def test_sync_failure_preserves(self):
        def f(r,p):return [{'number':47,'title':'[ART-005] test','html_url':'https://github.com/'+r+'/issues/47','state':'open'}] if p.startswith('issues?') else []
        self.e.sync(self.repo,f);self.assertEqual(len(self.e.view(self.repo)['records']),1);self.assertEqual(self.t('ART-005')['state'],'ready');self.assertRaises(OSError,self.e.sync,self.repo,lambda *x:(_ for _ in ()).throw(OSError('offline')));self.assertEqual(len(self.e.view(self.repo)['records']),1)
    def test_report(self):
        x=dict(version='1.0',project=self.repo,department='art',work_order='ART-005',issue=47,status='delivered',dependencies=[],deliverables=['PR #50'],validation=[],blockers=[],next_action='Lead review',approval_required=False);b='```monolith-report\n'+json.dumps(x)+'\n```';self.assertEqual(parse_report(b,self.repo,47),x);self.assertIsNone(parse_report(b,self.repo,46));x['deliverables']=[];self.assertIsNone(parse_report('```monolith-report\n'+json.dumps(x)+'\n```',self.repo,47))
    @fixture_time
    def test_projection(self):
        self.assertEqual(len(self.e.projection(self.repo)),8);self.assertEqual(next(x for x in self.e.projection(self.repo) if x['name']=='QA Engineer')['state'],'error');self.op(op='refresh',id='ART-005',note='Ready');self.op(op='transition',id='ART-005',state='submitted',note='Sent');self.assertEqual(next(x for x in self.e.projection(self.repo) if x['name']=='Art Director')['state'],'idle')
    def test_http(self):
        app=create_app(self.e);status=[]
        def call(path,method='GET',body=None,token=None):
            data=json.dumps(body).encode() if body else b'';env={'PATH_INFO':path,'REQUEST_METHOD':method,'HTTP_HOST':'127.0.0.1:19001','HTTP_ORIGIN':'http://127.0.0.1:19001','HTTP_X_MONOLITH_TOKEN':token,'CONTENT_LENGTH':str(len(data)),'wsgi.input':io.BytesIO(data)};return b''.join(app(env,lambda s,h:status.append(s)))
        m=json.loads(call('/api/view'));self.assertFalse(m['office']);self.assertEqual(len(json.loads(call('/agents'))),8);call('/api/action','POST',{'op':'seen'});self.assertEqual(status[-1],'403 Forbidden');call('/api/action','POST',{'op':'seen'},m['token']);self.assertEqual(status[-1],'200 OK');self.assertEqual(self.e.view(self.repo)['unread'],0)
if __name__=='__main__':unittest.main()
