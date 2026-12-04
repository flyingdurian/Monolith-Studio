import unittest,tempfile,json,copy
from pathlib import Path
from checkpoint import upgrade
from original_checkpoint import apply_m12,seed_monolith,PILOT,MONOLITH,CID
from coordination import CoordinationStudio,apply_reset
from engine import NOW

ROOT=Path(__file__).parent
class Reset(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'db';self.e=CoordinationStudio(self.path);upgrade(self.e,json.loads((ROOT/'seed.json').read_text()));apply_m12(self.e);seed_monolith(self.e);apply_reset(self.e);self.rows={}
 def tearDown(self):self.e.db.close();self.tmp.cleanup()
 def v(self,repo=PILOT):return self.e.view(repo)
 def task(self,id):return next(t for t in self.v()['tasks'] if t['id']==id)
 def a(self,**a):self.e.action(PILOT,a)
 def sync(self):self.e.sync(PILOT,lambda repo,path:self.rows.get(path.split('?')[0],[]))
 def pr(self,sha='a'*40):return {'number':60,'title':'[ART-006] deliver motion pack','html_url':'https://github.com/'+PILOT+'/pull/60','state':'open','head':{'sha':sha},'base':{'ref':'main'},'updated_at':NOW()}
 def comment(self,status='blocked',num=71,role='audio',order='AUDIO-005',issue=54,approval=False):
  x=dict(version='1.0',project=PILOT,department=role,work_order=order,issue=issue,status=status,dependencies=[],deliverables=['PR #60'] if status=='delivered' else [],validation=[],blockers=['Missing exact asset mapping'] if status=='blocked' else [],next_action='Inspect evidence',approval_required=approval)
  return {'id':num,'issue_url':'https://api.github.com/repos/'+PILOT+'/issues/'+str(issue),'html_url':'https://github.com/'+PILOT+'/issues/'+str(issue)+'#issuecomment-'+str(num),'updated_at':NOW(),'body':'```monolith-report\n'+json.dumps(x)+'\n```'}
 def test_real_baseline(self):
  p=self.v();self.assertEqual({t['id'] for t in p['tasks'] if t['eligible']},{'ENGINE-010','ART-006','AUDIO-005','GAMEPLAY-002'});c=next(c for c in p['candidate_history'] if c['id']==CID);self.assertTrue(c['qa_reviewed']);self.assertEqual(c['release_gate'],'hold');self.assertFalse(self.task('QA-004-'+CID[:10])['eligible']);self.assertFalse(self.task('ART-005')['eligible']);self.assertTrue(next(t for t in self.v(MONOLITH)['tasks'] if t['id']=='MON-ART-002')['eligible']);self.assertFalse(next(t for t in self.v(MONOLITH)['tasks'] if t['id']=='MON-ART-001')['eligible']);apply_reset(self.e);self.assertEqual(len(self.v()['tasks']),len(p['tasks']))
 def test_complete_loop(self):
  # Simulated future delivery, not real GitHub writing.
  self.a(op='transition',id='ART-006',state='submitted',note='TEST manual prompt submitted');self.assertFalse(self.task('ART-006')['eligible']);self.rows['pulls']=[self.pr()];self.rows['issues/comments']=[self.comment()];self.sync();p=self.v();s=next(s for s in p['briefing'] if s['kind']=='lead_review');self.assertEqual(s['role'],'lead');self.assertEqual(s['task'],'ART-006');self.assertEqual(self.task('ART-006')['state'],'submitted');self.assertFalse(self.task('AUDIO-005')['eligible']);self.assertTrue(any(x['kind']=='reported_blocker' for x in p['briefing']));self.assertFalse(any(x['kind']=='approval_request' for x in p['briefing']));n=p['unread'];self.sync();self.assertEqual(self.v()['unread'],n);self.a(op='signal_handoff',id=s['id'],note='TEST copied and sent Lead prompt');self.assertFalse(any(x['id']==s['id'] for x in self.v()['briefing']));self.rows['pulls']=[self.pr('b'*40)];self.sync();self.assertTrue(any(x['kind']=='lead_review' and x['id']!=s['id'] for x in self.v()['briefing']));self.assertFalse(self.v(MONOLITH).get('signals'))
 def test_new_order_proposal(self):
  self.rows['issues']=[{'number':56,'title':'[ENGINE-011] Future test order','state':'open','html_url':'https://github.com/'+PILOT+'/issues/56'},{'number':6,'title':'[ART-001] historical','state':'open','html_url':'https://github.com/'+PILOT+'/issues/6'}];self.sync();t=self.task('ENGINE-011');self.assertEqual(t['state'],'unknown');self.assertFalse(t['eligible']);self.assertTrue(any(s['kind']=='new_order' and s['task']=='ENGINE-011' for s in self.v()['briefing']));self.assertFalse(any(t['id']=='ART-001' for t in self.v()['tasks']));self.a(op='transition',id='ENGINE-011',state='ready',note='TEST verified scope');self.assertTrue(self.task('ENGINE-011')['eligible'])
 def test_approval_not_hold(self):
  self.rows['issues/comments']=[self.comment('approval',72,approval=True)];self.sync();self.assertTrue(any(x['kind']=='approval_request' for x in self.v()['briefing']));self.assertEqual(self.task('AUDIO-005')['state'],'ready');self.assertFalse(self.v()['candidate_history'][-1]['creative_acceptance']=='accepted')
 def test_candidate_guard(self):
  t=self.task('QA-004-'+CID[:10]);self.assertRaises(ValueError,self.a,op='dismiss_observation',id=t['id'],note='TEST');self.assertFalse(t['eligible']);self.assertRaises(ValueError,self.a,op='transition',id=t['id'],state='submitted',note='TEST');self.assertRaises(ValueError,self.a,op='candidate',candidate=copy.deepcopy(self.v()['candidate_history'][-1]['candidate']),note='TEST duplicate')
 def test_persistence(self):
  self.a(op='chat',role='lead',url='https://chatgpt.com/c/private-test');self.rows['pulls']=[self.pr()];self.sync();s=next(s for s in self.v()['briefing'] if s['kind']=='lead_review');self.a(op='signal_handoff',id=s['id'],note='TEST handled');other=CoordinationStudio(self.path);self.assertEqual(other.view(PILOT)['chats']['lead'],'https://chatgpt.com/c/private-test');self.assertTrue(other.view(PILOT)['signals'][s['id']]['acknowledged']);other.db.close()
if __name__=='__main__':unittest.main()
