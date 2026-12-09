import copy,hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from art_registry import Registry
from director_handoff import apply_reported_dispatch,apply_capability_result,apply_followup_plan,apply_art_d_dispatch,handoff_view,record_result
from lead_review import receive_verified,review_queue,PROJECT
from workflow_briefing import report_inbox,briefing
from test_reset import Reset,PILOT
class LeadReview(unittest.TestCase):
 def setUp(self):
  self.t=Reset();self.t.setUp();self.e=self.t.e
  self.reg=Registry(Path(self.t.tmp.name)/'intake')
  apply_reported_dispatch(self.e);apply_capability_result(self.e);apply_followup_plan(self.e);apply_art_d_dispatch(self.e)
  self.h=handoff_view(self.e,PROJECT)
  self.id='mon-art-003-b07-r991'
  data=b'test-only source bytes, not production art'
  m=dict(version='1.0',project=PROJECT,assignment='MON-ART-003',id=self.id,stage='interactions',creative_status='review-only',files=[dict(path='source.txt',kind='test-only',sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),license='synthetic fixture',provenance='test-only')])
  archive=Path(self.t.tmp.name)/(self.id+'.zip')
  with zipfile.ZipFile(archive,'w') as z:z.writestr('batch.json',json.dumps(m));z.writestr('source.txt',data)
  raw=archive.read_bytes();self.sha=hashlib.sha256(raw).hexdigest();self.row=self.reg.receive(archive,self.sha)
  self.claim=dict(version='1.0',plan=self.h['id'],action='ART-D',outcome='delivered',artifact=dict(name=archive.name,sha256=self.sha,bytes=len(raw)),summary='Test-only delivery')
  self.report(self.claim)
 def tearDown(self):self.t.tearDown()
 def report(self,x,n=991):
  k='comment:'+str(n);body=chr(96)*3+'monolith-handoff\n'+json.dumps(x)+'\n'+chr(96)*3
  row=dict(key=k,kind='comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-'+str(n),body=body)
  with self.e.lock,self.e.db:self.e.db.execute('INSERT OR REPLACE INTO records(repo,key,data) VALUES(?,?,?)',(PROJECT,k,json.dumps(row)))
 def queue(self):
  p=self.e.view(PROJECT);h=handoff_view(self.e,PROJECT)
  return review_queue(p,h,report_inbox(p,h),self.reg.list(PROJECT))
 def receipt(self,claim=None):
  p=self.e.view(PROJECT);h=handoff_view(self.e,PROJECT);x=report_inbox(p,h)[0]
  return receive_verified(self.e,self.reg,PROJECT,h['revision'],'ART-D',claim or x['claim_sha256'],self.id)
 def test_verified_receipt_not_completion(self):
  p=self.e.get(PROJECT);before=copy.deepcopy((p['tasks'],p['roles']))
  self.assertEqual(self.queue()['visual_state'],'normal')
  row=self.receipt();self.assertEqual(row['archive_sha256'],self.sha);self.assertEqual(row['verified_files'],1)
  self.assertEqual(self.queue()['visual_state'],'delivery-awaiting-lead-review')
  self.assertEqual(self.queue()['verified_pending'],['ART-D'])
  n=self.e.view(PROJECT)['unread'];self.assertEqual(self.receipt(),row);self.assertEqual(self.e.view(PROJECT)['unread'],n)
  self.assertEqual(handoff_view(self.e,PROJECT)['awaiting_results'],['ART-D'])
  p=self.e.get(PROJECT);self.assertEqual((p['tasks'],p['roles']),before)
  self.assertFalse(self.reg.selections())
  b=briefing(self.e.view(PROJECT),handoff_view(self.e,PROJECT),self.reg.list(PROJECT));self.assertEqual(b['approval_desk']['visual_state'],'normal');self.assertFalse(b['production_navigation'])
 def test_tampered_installed_source_denied(self):
  (self.reg.root(self.id)/'source.txt').write_text('tampered')
  with self.assertRaises(ValueError):self.receipt()
  self.assertEqual(self.queue()['visual_state'],'normal')
 def test_conflicting_claims_hold_verified_receipt(self):
  self.receipt();self.report({**self.claim,'summary':'Different evidence claim'},992)
  self.assertEqual(self.queue()['items'][0]['status'],'conflicting-claims')
  self.assertEqual(self.queue()['visual_state'],'normal')
  with self.assertRaises(ValueError):self.receipt()
 def test_wrong_bytes_and_revision(self):
  bad=copy.deepcopy(self.claim);bad['artifact']['bytes']+=1;self.report(bad)
  with self.assertRaises(ValueError):self.receipt()
  self.report(self.claim)
  with self.assertRaises(ValueError):receive_verified(self.e,self.reg,PROJECT,'old','ART-D','a'*64,self.id)
  with self.assertRaises(ValueError):receive_verified(self.e,self.reg,PILOT,self.h['revision'],'ART-D','a'*64,self.id)
 def test_lost_claim_or_registry_holds(self):
  self.receipt();p=self.e.view(PROJECT);h=handoff_view(self.e,PROJECT)
  self.assertEqual(review_queue(p,h,report_inbox(p,h))['visual_state'],'normal')
  p['sync_phase']='failed';self.assertEqual(review_queue(p,h,report_inbox(p,h),self.reg.list(PROJECT))['items'][0]['status'],'receipt-snapshot-incomplete')
  self.e.db.execute("DELETE FROM records WHERE repo=? AND key='comment:991'",(PROJECT,));self.e.db.commit()
  self.assertEqual(self.queue()['items'][0]['status'],'receipt-claim-not-currently-visible')
 def test_close_clears_review_indicator(self):
  row=self.receipt()
  record_result(self.e,PROJECT,self.h['revision'],'ART-D',dict(status='delivered-verified',evidence=row['report_url'],report_sha256=row['archive_sha256'],report_bytes=row['archive_bytes'],detail='Synthetic review finished; no creative acceptance'))
  self.assertEqual(self.queue()['items'],[]);self.assertEqual(self.queue()['visual_state'],'normal')
  self.assertEqual(handoff_view(self.e,PROJECT)['awaiting_results'],[])
if __name__=='__main__':unittest.main()
