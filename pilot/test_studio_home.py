import unittest,io,json
from types import SimpleNamespace
from studio_home import summarize,wrap,PROJECT,ART_KEYS
from coordination import CoordinationStudio
from engine import NOW
class Home(unittest.TestCase):
 def setUp(self):
  self.review=SimpleNamespace(public={'size':[1672,941],'stage':{'bays':{'lower-2':{'rect':[455,573,260,151],'label':[12,2,236,23],'insert':[35,28,180,123],'states':{'neutral':{'asset':'stage-lower-2-state-neutral'}}}}}},files={'approved-base':b'base','stage-lower-2-state-neutral':b'neutral','stage-lower-3-state-neutral':b'other'})
  self.e=CoordinationStudio(':memory:')
  self.e.seed(dict(repo=PROJECT,name='Studio',roles={'lead':'Lead','pixel-art':'Artist','director':'Director'},tasks=[],records=[],captured=NOW(),source='fixture',build='Unknown',rules='test'))
  self.e.seed(dict(repo='other/repo',name='Other',roles={'lead':'Lead'},tasks=[],records=[],captured=NOW(),source='fixture',build='Unknown',rules='test'))
 def tearDown(self):self.e.db.close()
 def test_scope_and_roster(self):
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual(len(model['members']),4);self.assertEqual(model['vacant'],6)
  self.assertEqual([m['role'] for m in model['members'] if m['art']],['pixel-art'])
  self.assertEqual(model['members'][2]['state'],'trial-held')
  app=wrap(lambda e,s:[],self.e,self.review,'fixture',True)
  def get(path,query):
   status=[];raw=b''.join(app(dict(PATH_INFO=path,REQUEST_METHOD='GET',QUERY_STRING=query),lambda s,h:status.append(s)));return status[0],raw
  self.assertEqual(get('/home-assets/approved-base','project='+PROJECT),('200 OK',b'base'))
  for q in ('','project=other/repo','project='+PROJECT+'&project=other/repo'):self.assertTrue(get('/home-assets/approved-base',q)[0].startswith('404'))
  self.assertTrue(get('/home-assets/stage-lower-3-state-neutral','project='+PROJECT)[0].startswith('404'))
  self.assertTrue(get('/api/home','project=other/repo')[0].startswith('404'))
  hq=SimpleNamespace(project=PROJECT,files={'lead-developer-neutral':b'lead','creative-director-neutral':b'director','kapi-neutral':b'other'})
  app=wrap(lambda e,s:[],self.e,self.review,'fixture',True,hq=hq)
  self.assertEqual(get('/home-portraits/lead','project='+PROJECT),('200 OK',b'lead'))
  self.assertEqual(get('/home-portraits/director','project='+PROJECT),('200 OK',b'director'))
  self.assertTrue(get('/home-portraits/kapi','project='+PROJECT)[0].startswith('404'))
  self.assertTrue(get('/home-portraits/lead','project=other/repo')[0].startswith('404'))
 def test_queue_not_activation(self):
  before=self.e.get(PROJECT)['tasks'];other=self.e.get('other/repo')
  action={'op':'studio_queue','items':[{'role':'lead','prompt':'Review current delivery'},{'role':'qa-trial','prompt':'Review test scope'}]}
  self.e.action(PROJECT,action);self.e.action(PROJECT,action)
  p=self.e.get(PROJECT);self.assertEqual(p['tasks'],before);self.assertEqual(len(p['studio_outbox']),2);self.assertTrue(all(q['state']=='queued-not-activated' for q in p['studio_outbox']))
  with self.assertRaises(ValueError):self.e.action('other/repo',action)
  self.assertEqual(self.e.get('other/repo'),other)
 def test_structured_claims(self):
  from studio_home import parse_studio_report
  report=dict(version='1',project=PROJECT,role='lead',work_order='HOME-01',state='delivered',summary='Source committed',next_action='Review exact candidate',blockers=[],deliveries=['PR #7'],assignments=[dict(role='qa-trial',prompt='Review approved candidate')])
  fence=chr(96)*3
  row=dict(kind='comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-123',updated=NOW(),body=fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence)
  self.assertEqual(parse_studio_report(row)['role'],'lead')
  self.assertIsNone(parse_studio_report({**row,'url':row['url'].replace('/issues/4','/issues/5')}))
  report['role']='pixel-art'
  self.assertIsNone(parse_studio_report({**row,'body':fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence}))
 def test_drafts_are_prefilled_and_safe(self):
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual(model['suggested_recipients'],['lead'])
  self.assertEqual(set(model['drafts']),{'lead','pixel-art','qa-trial','animation-trial'})
  self.assertTrue(all('docs/STUDIO-REPORT-1.md' in v for v in model['drafts'].values()))
  self.assertIn('do not start new production',model['drafts']['qa-trial'])
  self.assertEqual(self.e.get(PROJECT)['tasks'],[])
 def test_receipt_and_ticket(self):
  from studio_home import report_projection
  action={'op':'studio_queue','items':[{'role':'lead','prompt':'Review current delivery'}]}
  self.e.action(PROJECT,action)
  q=self.e.get(PROJECT)['studio_outbox'][0]
  self.assertRegex(q['work_order'],r'^STUDIO-[a-f0-9]{24}$')
  report=dict(version='1',project=PROJECT,role='lead',work_order=q['work_order'],state='review',summary='Source checked',next_action='Review report',blockers=[],deliveries=['PR #7'],assignments=[])
  fence=chr(96)*3
  row=dict(key='comment:22',kind='comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-22',updated=NOW(),body=fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence)
  with self.e.db:self.e.db.execute('INSERT INTO records VALUES(?,?,?)',(PROJECT,row['key'],json.dumps(row)))
  model=summarize(self.e.view(PROJECT),self.review,True)
  receipt=model['return_reports'][0]['receipt']
  self.assertEqual(model['outbox'][0]['return_report']['receipt'],receipt)
  self.assertEqual(model['outbox'][0]['lifecycle'],'returned')
  self.assertEqual(model['outbox'][0]['state'],'queued-not-activated')
  self.assertEqual(model['actions'][0]['receipt'],receipt)
  with self.assertRaises(ValueError):self.e.action('other/repo',{'op':'studio_review_report','receipt':receipt})
  with self.assertRaises(ValueError):self.e.action(PROJECT,{'op':'studio_review_report','receipt':'0'*64})
  self.e.action(PROJECT,{'op':'studio_review_report','receipt':receipt})
  self.e.action(PROJECT,{'op':'studio_review_report','receipt':receipt})
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertTrue(model['return_reports'][0]['reviewed']);self.assertEqual(model['actions'],[])
  self.assertEqual(model['outbox'][0]['lifecycle'],'reviewed')
  self.assertEqual(model['members'][0]['state'],'reviewed')
  self.assertEqual(model['queue_summary'],dict(pending=0,conflicts=0,legacy=0,returned=1))
  self.assertEqual(self.e.get(PROJECT)['studio_outbox'][0],q)
  self.assertEqual(len(self.e.get(PROJECT)['studio_report_reviews']),1)
  report['summary']='Updated evidence'
  row['body']=fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence
  with self.e.db:self.e.db.execute('UPDATE records SET data=? WHERE repo=? AND key=?',(json.dumps(row),PROJECT,row['key']))
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertFalse(model['return_reports'][0]['reviewed'])
  self.assertNotEqual(model['actions'][0]['receipt'],receipt)
 def test_distinct_reports_not_hidden_by_latest(self):
  fence=chr(96)*3
  for i in (1,2):
   report=dict(version='1',project=PROJECT,role='lead',work_order='FIX-'+str(i),state='review',summary='Review evidence',next_action='Review',blockers=[],deliveries=[],assignments=[])
   row=dict(key='comment:'+str(i),kind='comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-'+str(i),updated=NOW(),body=fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence)
   with self.e.db:self.e.db.execute('INSERT INTO records VALUES(?,?,?)',(PROJECT,row['key'],json.dumps(row)))
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual({a['task'] for a in model['actions']},{'FIX-1','FIX-2'})
  self.e.action(PROJECT,{'op':'studio_review_report','receipt':model['actions'][0]['receipt']})
  model=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual(len(model['actions']),1)
 def test_explicit_handoff_selection(self):
  self.e.action(PROJECT,{'op':'studio_queue','items':[{'role':'lead','prompt':'Check integration'},{'role':'qa-trial','prompt':'Review prior scope'}]})
  q=self.e.get(PROJECT)['studio_outbox'][0]
  a={'op':'studio_handoff_select','role':q['role'],'work_order':q['work_order']}
  before=self.e.get(PROJECT)['studio_outbox']
  with self.assertRaises(ValueError):self.e.action('other/repo',a)
  with self.assertRaises(ValueError):self.e.action(PROJECT,{**a,'role':'qa-trial'})
  self.e.action(PROJECT,a)
  m=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual(m['handoff']['work_order'],q['work_order'])
  self.assertEqual(self.e.get(PROJECT)['studio_outbox'],before)
  self.assertEqual(self.e.get(PROJECT)['tasks'],[])
  raw=self.e.get(PROJECT);raw['studio_handoff']['selected_at']='2000-01-01T00:00:00Z';self.e.save(raw)
  self.assertIsNone(summarize(self.e.view(PROJECT),self.review,True)['handoff'])
 def test_lifecycle_projection(self):
  from studio_home import queue_projection
  q=dict(role='lead',work_order='STUDIO-'+'a'*24,at='2026-01-01T00:00:00+00:00',state='queued-not-activated')
  r=dict(role='lead',work_order=q['work_order'],updated='2026-01-02T00:00:00+00:00',reviewed=False)
  p={'studio_outbox':[q,{'role':'lead','state':'queued-not-activated'}]}
  for reports,expected in [([], 'pending'),([r],'returned'),([{**r,'reviewed':True}],'reviewed'),([r,r],'conflict'),([{**r,'role':'pixel-art'}],'pending'),([{**r,'updated':'2025-01-01T00:00:00+00:00'}],'pending')]:
   result=queue_projection(p,reports)
   self.assertEqual(result[0]['lifecycle'],expected)
   self.assertEqual(result[1]['lifecycle'],'legacy')
   self.assertEqual(q['state'],'queued-not-activated')
   self.assertNotIn('lifecycle',q)
 def test_reviewed_suggestion_not_reissued(self):
  from studio_home import instruction_key,instruction_eligibility
  import hashlib
  prompt=summarize(self.e.view(PROJECT),self.review,True)['drafts']['lead']
  old_key=hashlib.sha256((PROJECT+'\\0'+'lead'+'\\0'+prompt).encode()).hexdigest()
  self.assertEqual(instruction_key(PROJECT,'lead',prompt),old_key)
  action={'op':'studio_queue','items':[{'role':'lead','prompt':prompt}]}
  self.e.action(PROJECT,action);q=self.e.get(PROJECT)['studio_outbox'][0]
  self.assertEqual(q['id'],old_key)
  report=dict(version='1',project=PROJECT,role='lead',work_order=q['work_order'],state='review',summary='Returned fixture',next_action='Original instruction already handled',blockers=[],deliveries=[],assignments=[])
  fence=chr(96)*3
  row=dict(key='comment:33',kind='comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-33',updated=NOW(),body=fence+'monolith-studio-report\n'+json.dumps(report)+'\n'+fence)
  with self.e.db:self.e.db.execute('INSERT INTO records VALUES(?,?,?)',(PROJECT,row['key'],json.dumps(row)))
  receipt=summarize(self.e.view(PROJECT),self.review,True)['return_reports'][0]['receipt']
  self.e.action(PROJECT,{'op':'studio_review_report','receipt':receipt})
  m=summarize(self.e.view(PROJECT),self.review,True)
  self.assertEqual(m['drafts']['lead'],prompt)
  self.assertEqual(m['draft_eligibility']['lead'],'reviewed')
  self.assertEqual(instruction_eligibility(m['outbox'],'lead',' '+prompt+' '),'reviewed')
  before=self.e.get(PROJECT);other=self.e.get('other/repo')
  with self.assertRaises(ValueError):self.e.action(PROJECT,action)
  with self.assertRaises(ValueError):self.e.action(PROJECT,{'op':'studio_queue','items':[{'role':'qa-trial','prompt':'New fixture'},*action['items']]})
  with self.assertRaises(ValueError):self.e.action(PROJECT,{'op':'studio_handoff_select','role':'lead','work_order':q['work_order']})
  self.assertEqual(self.e.get(PROJECT),before)
  self.assertEqual(self.e.get('other/repo'),other)
  distinct={'op':'studio_queue','items':[{'role':'lead','prompt':'Inspect distinct synthetic handoff evidence only'}]}
  self.e.action(PROJECT,distinct);self.e.action(PROJECT,distinct)
  m=summarize(self.e.view(PROJECT),self.review,True);self.assertEqual(len(m['outbox']),2)
  pending=m['outbox'][1];self.assertEqual(pending['lifecycle'],'pending');self.assertNotEqual(pending['work_order'],q['work_order'])
  self.e.action(PROJECT,{'op':'studio_handoff_select','role':'lead','work_order':pending['work_order']})
  m=summarize(self.e.view(PROJECT),self.review,True);self.assertEqual(m['handoff']['work_order'],pending['work_order'])
  self.assertEqual(m['outbox'][0]['lifecycle'],'reviewed');self.assertEqual(self.e.get(PROJECT)['studio_outbox'][0],q)
  self.assertEqual(self.e.get(PROJECT)['tasks'],[])
if __name__=='__main__':unittest.main()
