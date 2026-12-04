import unittest,tempfile,json,copy,urllib.error
from pathlib import Path
from checkpoint import Studio,upgrade
from protocol11 import candidate_id,parse_v11
from polling import Poller
from engine import parse_report
ROOT=Path(__file__).parent
class M11(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'db';self.e=Studio(self.path);self.seed=json.loads((ROOT/'seed.json').read_text());upgrade(self.e,self.seed);self.repo=self.seed['repo']
 def tearDown(self):self.e.db.close();self.tmp.cleanup()
 def v(self):return self.e.view(self.repo)
 def t(self,id):return next(t for t in self.v()['tasks'] if t['id']==id)
 def act(self,**a):self.e.action(self.repo,a)
 def test_baseline(self):
  self.assertEqual(self.t('ART-005')['dimensions']['integration'],'not_integrated');self.assertFalse(self.t('ART-005')['eligible']);self.assertEqual(self.t('QA-004')['dimensions']['assignment'],'completed');self.assertEqual(self.t('QA-004')['dimensions']['release_gate'],'hold');self.assertFalse(self.t('QA-004')['eligible'])
 def test_exact_candidate(self):
  c=copy.deepcopy(self.seed['candidate_history'][0]['candidate']);self.assertRaises(ValueError,self.act,op='candidate',candidate=c,note='duplicate');c['version']='renamed';self.assertRaises(ValueError,self.act,op='candidate',candidate=c,note='same bytes');c['source_commit']='a'*40;c['packages'][0]['sha256']='b'*64;self.act(op='candidate',candidate=c,note='TEST only');id='QA-004-'+candidate_id(c)[:10];self.assertTrue(self.t(id)['eligible']);self.act(op='transition',id=id,state='submitted',note='test');self.assertFalse(self.t(id)['eligible']);self.act(op='dimensions',id=id,dimensions={'assignment':'completed','validation_outcome':'fail','release_gate':'hold'},note='test QA finished');self.assertFalse(self.t(id)['eligible']);self.assertTrue(self.v()['candidate_history'][-1]['qa_reviewed']);self.assertEqual(self.v()['candidate_history'][-1]['release_gate'],'hold')
 def test_upgrade(self):
  self.act(op='chat',role='art',url='https://chatgpt.com/c/test');upgrade(self.e,self.seed);self.assertEqual(self.v()['chats']['art'],'https://chatgpt.com/c/test')
 def test_v11(self):
  c=self.seed['candidate_history'][0]['candidate'];x=dict(version='1.1',project=self.repo,department='qa',work_order='QA-004',issue=33,assignment='completed',validation_outcome='fail',integration='not_applicable',release_gate='hold',creative_acceptance='not_applicable',readiness='await_delivery',candidate=c,dependencies=[dict(work_order='ENGINE-008',gate='delivered',candidate_id=candidate_id(c))],deliverables=['PR #40'],validation=['P0 reproduced'],blockers=[],next_action='Await new exact candidate',approval_required=False);self.assertEqual(parse_report('```monolith-report\n'+json.dumps(x)+'\n```',self.repo,33),x);x['candidate']['packages'][0]['sha256']='bad';self.assertIsNone(parse_v11(x,self.repo,33))
 def test_poll_rate_limit(self):
  t=[1000];calls=[]
  def fetch(*a):calls.append(a);raise urllib.error.HTTPError('https://api.github.com',429,'rate limit',{'Retry-After':'600'},None)
  poll=Poller(self.e,fetch,lambda:t[0]);n=len(self.v()['records']);self.assertFalse(poll.run_once(self.repo));self.assertEqual(len(self.v()['records']),n);t[0]+=300;self.assertFalse(poll.run_once(self.repo,True));self.assertEqual(len(calls),1);t[0]+=400;self.assertFalse(poll.run_once(self.repo));self.assertEqual(len(calls),2)
 def test_sync_dedupe(self):
  def f(r,p):return [{'number':50,'title':'[ART-005] deliver','html_url':'https://github.com/'+r+'/pull/50','state':'open','head':{'sha':'a'*40},'base':{'ref':'main'}}] if p.startswith('pulls?') else []
  self.e.sync(self.repo,f);count=self.v()['unread'];self.e.sync(self.repo,f);self.assertEqual(self.v()['unread'],count);self.assertEqual(self.t('ART-005')['observations'][0]['head_sha'],'a'*40);self.assertFalse(self.t('ART-005')['eligible'])
if __name__=='__main__':unittest.main()
