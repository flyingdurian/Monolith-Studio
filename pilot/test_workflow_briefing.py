import unittest,copy,json
from director_handoff import apply_art_d_dispatch,apply_art_d_result,ART_D_RESULT,apply_visual_plan,VISUAL_PLAN,apply_art_e_dispatch,apply_art_e_result,apply_layout_plan,LAYOUT_PLAN,apply_layout_dispatch,apply_qa_a_result,QA_A_RESULT,apply_art_f_result,ART_F_RESULT
from director_handoff import apply_reported_dispatch,handoff_view,apply_capability_result,apply_followup_plan,record_sent,record_result,revision,PLAN,NEXT_PLAN,install_plan,ART_B_RESULT
from workflow_briefing import approval_desk,briefing,report_inbox,readiness_diagnostics,PROJECT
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
 def test_capability_result_idempotent_and_not_new_role(self):
  apply_reported_dispatch(self.e);p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']))
  apply_capability_result(self.e);h=handoff_view(self.e,PROJECT);self.assertEqual(h['awaiting_results'],['ART-B']);self.assertTrue(h['all_sent'])
  w=briefing(self.e.view(PROJECT),h);self.assertEqual(w['lanes'][1]['status'],'trial-closed-blocked');self.assertEqual(w['lanes'][0]['status'],'prompt-sent-result-pending')
  self.assertIn('7431519598',w['lanes'][1]['evidence']);n=self.e.view(PROJECT)['unread'];apply_capability_result(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
  p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
 def test_revision_rollover_and_immutable_result(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e)
  with self.assertRaises(ValueError):install_plan(self.e,NEXT_PLAN)
  apply_followup_plan(self.e);h=handoff_view(self.e,PROJECT);self.assertEqual(h['id'],NEXT_PLAN['id']);self.assertFalse(h['all_sent']);self.assertEqual([x['action'] for x in h['history']],['ART-B','CAP-A'])
  self.assertEqual(h['history'][0]['result']['status'],'delivered-technically-integrated')
  with self.assertRaises(ValueError):record_sent(self.e,PROJECT,revision(),'ART-B')
  with self.assertRaises(ValueError):record_result(self.e,PROJECT,revision(),'ART-B',{**ART_B_RESULT,'detail':'Conflicting'})
  n=self.e.view(PROJECT)['unread'];apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
  h=record_sent(self.e,PROJECT,h['revision'],'ART-D');self.assertEqual(h['awaiting_results'],['ART-D']);self.assertTrue(h['all_sent'])
  self.assertEqual(briefing(self.e.view(PROJECT),h)['lanes'][0]['status'],'prompt-sent-result-pending')
 def test_untrusted_report_inbox(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e)
  h=handoff_view(self.e,PROJECT);h=record_sent(self.e,PROJECT,h['revision'],'ART-D')
  p=self.e.view(PROJECT);x=dict(version='1.0',plan=h['id'],action='ART-D',outcome='delivered',artifact=dict(name='test.zip',sha256='a'*64,bytes=100),summary='test-only claim')
  def row(x,n=1,url=None):return dict(kind='comment',url=url or 'https://github.com/'+PROJECT+'/issues/4#issuecomment-'+str(n),body=chr(96)*3+'monolith-handoff\n'+json.dumps(x)+'\n'+chr(96)*3)
  p['records']=[row(x),row(x,2),row({**x,'plan':'old'},3),row({**x,'artifact':None},4),row(x,5,'https://github.com/'+PROJECT+'/issues/3#issuecomment-5')]
  before=copy.deepcopy(p);a=report_inbox(p,h);self.assertEqual(len(a),1);self.assertEqual(a[0]['status'],'unverified-claim');self.assertEqual(p,before);self.assertEqual(handoff_view(self.e,PROJECT)['awaiting_results'],['ART-D'])
  p['records'].append(row({**x,'summary':'different report'},6));self.assertTrue(all(q['conflicting_claims'] for q in report_inbox(p,h)))
  p['records']=[row({**x,'outcome':'blocked','artifact':None})];self.assertEqual(report_inbox(p,h)[0]['outcome'],'blocked')
 def test_art_d_closed_without_local_art_or_acceptance(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e)
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']));apply_art_d_result(self.e)
  h=handoff_view(self.e,PROJECT);self.assertEqual(h['awaiting_results'],[]);self.assertEqual(h['parallel'][0]['reconciled_result'],ART_D_RESULT)
  w=briefing(self.e.view(PROJECT),h);self.assertEqual(w['lead_review']['visual_state'],'normal');self.assertEqual(w['approval_desk']['visual_state'],'normal')
  n=self.e.view(PROJECT)['unread'];apply_art_d_result(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n);p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
 def test_visual_plan_after_art_d_closure(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e)
  with self.assertRaises(ValueError):apply_visual_plan(self.e)
  apply_art_d_result(self.e);apply_visual_plan(self.e);h=handoff_view(self.e,PROJECT);self.assertEqual(h['id'],VISUAL_PLAN['id']);self.assertFalse(h['all_sent']);self.assertEqual(h['parallel'][0]['id'],'ART-E');self.assertEqual([x['action'] for x in h['history']],['ART-B','CAP-A','ART-D']);n=self.e.view(PROJECT)['unread'];apply_visual_plan(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
 def test_art_e_dispatch_is_idempotent(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e)
  apply_art_e_dispatch(self.e);h=handoff_view(self.e,PROJECT);self.assertTrue(h['all_sent']);self.assertEqual(h['awaiting_results'],['ART-E']);self.assertIn('7432995368',h['parallel'][0]['manual_record']['evidence']);n=self.e.view(PROJECT)['unread'];apply_art_e_dispatch(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
 def test_art_e_partial_closure_and_next_parallel_plan(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e);apply_art_e_dispatch(self.e)
  with self.assertRaises(ValueError):apply_layout_plan(self.e)
  p=self.e.get(PROJECT);prior=copy.deepcopy((p['tasks'],p['roles']));apply_art_e_result(self.e);apply_layout_plan(self.e);h=handoff_view(self.e,PROJECT)
  self.assertEqual(h['id'],LAYOUT_PLAN['id']);self.assertEqual([a['id'] for a in h['parallel']],['ART-F','QA-A']);self.assertFalse(h['all_sent']);self.assertEqual(h['history'][-1]['action'],'ART-E');self.assertIn('Independent redraw not achieved',h['history'][-1]['result']['detail']);self.assertEqual((self.e.get(PROJECT)['tasks'],self.e.get(PROJECT)['roles']),prior)
 def test_layout_dispatch_migration_is_idempotent(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e);apply_art_e_dispatch(self.e);apply_art_e_result(self.e);apply_layout_plan(self.e)
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']));apply_layout_dispatch(self.e)
  h=handoff_view(self.e,PROJECT);self.assertTrue(h['all_sent']);self.assertEqual(h['awaiting_results'],['ART-F','QA-A'])
  self.assertTrue(all('7433343019' in a['manual_record']['evidence'] for a in h['parallel']))
  n=self.e.view(PROJECT)['unread'];apply_layout_dispatch(self.e);self.assertEqual(self.e.view(PROJECT)['unread'],n)
  p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
 def test_qa_a_partial_result_closes_only_trial(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e);apply_art_e_dispatch(self.e);apply_art_e_result(self.e);apply_layout_plan(self.e);apply_layout_dispatch(self.e)
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']));apply_qa_a_result(self.e)
  h=handoff_view(self.e,PROJECT);self.assertEqual(h['awaiting_results'],['ART-F']);self.assertEqual(h['parallel'][1]['reconciled_result'],QA_A_RESULT);self.assertTrue(h['all_sent'])
  n=self.e.view(PROJECT)['unread'];apply_qa_a_result(self.e);self.assertEqual(n,self.e.view(PROJECT)['unread']);self.assertEqual((self.e.get(PROJECT)['tasks'],self.e.get(PROJECT)['roles']),before)
 def test_art_f_verified_diagnostic_closes_plan_without_roster_or_task_changes(self):
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e);apply_art_e_dispatch(self.e);apply_art_e_result(self.e);apply_layout_plan(self.e);apply_layout_dispatch(self.e);apply_qa_a_result(self.e)
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']))
  apply_art_f_result(self.e);h=handoff_view(self.e,PROJECT)
  self.assertTrue(h['all_sent']);self.assertEqual(h['awaiting_results'],[])
  self.assertEqual(h['parallel'][0]['reconciled_result'],ART_F_RESULT);self.assertEqual(h['parallel'][1]['reconciled_result'],QA_A_RESULT)
  self.assertIn('no active scene',ART_F_RESULT['detail']);self.assertIsNone(handoff_view(self.e,'flyingdurian/stickman-vancouver'))
  n=self.e.view(PROJECT)['unread'];apply_art_f_result(self.e);self.assertEqual(n,self.e.view(PROJECT)['unread']);p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
 def test_assignment_reconciliation_preserves_parent_and_current_closure(self):
  from workflow_briefing import assignment_reconciliation
  from direction_c import apply_direction_c
  apply_direction_c(self.e)
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e);apply_art_d_result(self.e);apply_visual_plan(self.e);apply_art_e_dispatch(self.e);apply_art_e_result(self.e);apply_layout_plan(self.e);apply_layout_dispatch(self.e);apply_qa_a_result(self.e)
  p=self.e.view(PROJECT);before=copy.deepcopy(p);h=handoff_view(self.e,PROJECT);a=assignment_reconciliation(p,h);self.assertFalse(a['current_plan_closed']);self.assertEqual(p,before)
  apply_art_f_result(self.e);p=self.e.view(PROJECT);before=copy.deepcopy(p);h=handoff_view(self.e,PROJECT);a=briefing(p,h)['assignment_reconciliation'];self.assertTrue(a['current_plan_closed']);self.assertEqual(a['parent']['id'],'MON-ART-003');self.assertEqual(a['parent']['readiness'],next(t for t in p['tasks'] if t['id']=='MON-ART-003')['dimensions']['readiness']);self.assertEqual([x['result'] for x in a['actions']],['delivered-verified','trial-closed-blocked']);self.assertEqual(p,before);self.assertIsNone(assignment_reconciliation(self.e.view(PILOT),h))
  t=next(t for t in p['tasks'] if t['id']=='MON-ART-003');t['state']='approval';t['stale']=False;t.pop('observed_blocker',None);t['dimensions'].update(readiness='await_decision',creative_acceptance='pending');self.assertIn('Inspect recorded Director decision requests',briefing(p,h)['director_next'])
  p['tasks']=[t for t in p['tasks'] if t['id']!='MON-ART-003'];self.assertIsNone(assignment_reconciliation(p,h)['parent'])
 def test_approval_projection_only(self):
  p={'tasks':[{'id':'A','title':'Test','state':'delivered','source':'director local record','refs':['https://github.com/example/repo/issues/1'],'dimensions':{'readiness':'await_decision','creative_acceptance':'pending'}}]}
  prior=copy.deepcopy(p);self.assertEqual(approval_desk(p)['visual_state'],'pending-review');self.assertEqual(p,prior)
  for field,value in [('stale',True),('observed_blocker',{'reason':'test'}),('refs',[]),('state','blocked')]:
   q=copy.deepcopy(p);q['tasks'][0][field]=value;self.assertEqual(approval_desk(q)['visual_state'],'normal');self.assertEqual(len(approval_desk(q)['held_requests']),1)
  p['tasks'][0]['dimensions']['creative_acceptance']='accepted';self.assertEqual(approval_desk(p)['visual_state'],'normal')
 def test_claim_not_approval(self):
  p={'tasks':[],'signals':{'x':{'kind':'approval_request','task':'A','detail':'Test','acknowledged':False}}}
  self.assertEqual(approval_desk(p)['visual_state'],'normal');self.assertEqual(len(approval_desk(p)['unreconciled_claims']),1)
 def test_readiness_explains_existing_gate_and_does_not_mutate(self):
  from coordination import CoordinationStudio
  from engine import NOW
  base=dict(role='lead',state='ready',deps=[],dimensions={},at=NOW())
  def task(id,**kw):return dict(base,id=id,**{})|kw
  p={'repo':PROJECT,'tasks':[task('A',deps=['B@validated','absent@accepted']),task('B',role='director',state='delivered'),task('C',state='working'),task('D',stale=True,observed_delivery={'url':'test'}),task('E',role='pixel-art',dimensions={'readiness':'await_decision'}),task('F',role='pixel-art',candidate_dependency='unavailable'),task('G',role='other'),task('QA-004',role='qa'),task('H',role='qa',candidate_dependency='reviewed'),task('I',role='other',repository_review_completed=True)],'candidate_history':[{'id':'reviewed','delivery_confirmed':True,'qa_reviewed':True}]}
  for t in p['tasks']:
   if t.get('stale'):t['at']='2000-01-01T00:00:00+00:00'
   t['eligible']=CoordinationStudio.eligible(p,t)
  prior=copy.deepcopy(p);r=readiness_diagnostics(p);rows={x['task']:x for x in r['rows']}
  self.assertEqual(p,prior);self.assertEqual(r['eligible_count'],1);self.assertEqual(r['total'],10)
  self.assertEqual(rows['A']['dependencies'],[dict(task='B',gate='validated',recorded_state='delivered',met=False),dict(task='absent',gate='accepted',recorded_state='missing',met=False)])
  for key,needle in [('A','Same role'),('D','stale'),('D','Delivery observation'),('E','await decision'),('F','not confirmed'),('G','manual submission'),('QA-004','candidate-specific'),('H','already reviewed'),('I','already completed')]:self.assertTrue(any(needle in x for x in rows[key]['reasons']),(key,rows[key]))
 def test_readiness_projects_match_authoritative_view(self):
  for project in (PROJECT,PILOT):
   p=self.e.view(project);before=copy.deepcopy(p);r=readiness_diagnostics(p)
   self.assertEqual(r['project'],project);self.assertEqual({x['task']:x['eligible'] for x in r['rows']},{t['id']:t['eligible'] for t in p['tasks']});self.assertEqual(p,before)
if __name__=='__main__':unittest.main()
