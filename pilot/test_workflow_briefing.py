import unittest,copy
from director_handoff import apply_reported_dispatch,handoff_view
from workflow_briefing import approval_desk,briefing,PROJECT
from test_reset import Reset,PILOT
class WorkflowBriefing(unittest.TestCase):
 def setUp(self):
  self.t=Reset();self.t.setUp();self.e=self.t.e
 def tearDown(self):self.t.tearDown()
 def test_dispatch_migration(self):
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']));apply_reported_dispatch(self.e)
  h=handoff_view(self.e,PROJECT);self.assertTrue(h['all_sent']);self.assertTrue(all('7431504346' in a['manual_record']['evidence'] for a in h['parallel']))
  n=self.e.view(PROJECT)['unread'];apply_reported_dispatch(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
  p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
  w=briefing(self.e.view(PROJECT),h);self.assertEqual([a['status'] for a in w['lanes'][:2]],['prompt-sent-result-pending']*2);self.assertFalse(w['production_navigation']);self.assertIsNone(briefing(self.e.view(PILOT),None))
 def test_approval_projection_only(self):
  p={'tasks':[{'id':'A','title':'Test','state':'delivered','source':'director local record','refs':['https://github.com/example/repo/issues/1'],'dimensions':{'readiness':'await_decision','creative_acceptance':'pending'}}]}
  prior=copy.deepcopy(p);self.assertEqual(approval_desk(p)['visual_state'],'pending-review');self.assertEqual(p,prior)
  for field,value in [('stale',True),('observed_blocker',{'reason':'test'}),('refs',[]),('state','blocked')]:
   q=copy.deepcopy(p);q['tasks'][0][field]=value;self.assertEqual(approval_desk(q)['visual_state'],'normal');self.assertEqual(len(approval_desk(q)['held_requests']),1)
  p['tasks'][0]['dimensions']['creative_acceptance']='accepted';self.assertEqual(approval_desk(p)['visual_state'],'normal')
 def test_claim_not_approval(self):
  p={'tasks':[],'signals':{'x':{'kind':'approval_request','task':'A','detail':'Test','acknowledged':False}}}
  self.assertEqual(approval_desk(p)['visual_state'],'normal');self.assertEqual(len(approval_desk(p)['unreconciled_claims']),1)
if __name__=='__main__':unittest.main()
