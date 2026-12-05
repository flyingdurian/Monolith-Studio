import unittest,json,io
from director_handoff import PLAN,revision,handoff_view,record_sent
from launch import create_app
from coordination import CoordinationStudio
from test_reset import Reset,MONOLITH,PILOT
class DirectorHandoff(unittest.TestCase):
 def setUp(self):
  self.t=Reset();self.t.setUp();self.e=self.t.e
 def tearDown(self):self.t.tearDown()
 def test_explicit_parallel_and_return(self):
  h=handoff_view(self.e,MONOLITH);self.assertEqual(h['return_timing'],'immediately_after_dispatch');self.assertEqual([a['id'] for a in h['parallel']],['ART-B','CAP-A']);self.assertFalse(h['all_sent']);self.assertIsNone(handoff_view(self.e,PILOT))
 def test_manual_ack_persistent_idempotent_no_roster_change(self):
  p=self.e.get(MONOLITH);n=len(p['tasks']);roles=p['roles']
  h=record_sent(self.e,MONOLITH,revision(),'ART-B');stamp=h['parallel'][0]['manual_record']
  self.assertEqual(record_sent(self.e,MONOLITH,revision(),'ART-B')['parallel'][0]['manual_record'],stamp)
  self.assertFalse(h['all_sent']);h=record_sent(self.e,MONOLITH,revision(),'CAP-A');self.assertTrue(h['all_sent'])
  other=CoordinationStudio(self.t.path)
  try:self.assertTrue(handoff_view(other,MONOLITH)['all_sent']);p=other.get(MONOLITH);self.assertEqual(len(p['tasks']),n);self.assertEqual(p['roles'],roles)
  finally:other.db.close()
 def test_stale_unknown_cross_project(self):
  for p,r,a in [(MONOLITH,'old','ART-B'),(MONOLITH,revision(),'fake'),(PILOT,revision(),'ART-B')]:
   with self.assertRaises(ValueError):record_sent(self.e,p,r,a)
  self.assertFalse(handoff_view(self.e,MONOLITH)['all_sent'])
 def test_actual_wsgi_project_and_nonce(self):
  app=create_app(self.e);token=None
  def req(path,data=None,auth=True,scope=None):
   nonlocal token
   payload=json.dumps(data).encode() if data is not None else b''
   env={'QUERY_STRING':('project='+scope) if scope else '', 'PATH_INFO':path,'REQUEST_METHOD':'POST' if data is not None else 'GET','HTTP_HOST':'127.0.0.1:19001','HTTP_ORIGIN':'http://127.0.0.1:19001','HTTP_X_MONOLITH_TOKEN':token if auth else '', 'CONTENT_LENGTH':str(len(payload)),'wsgi.input':io.BytesIO(payload)}
   status=[];result=json.loads(b''.join(app(env,lambda s,h:status.append(s))));return status[0],result
  _,v=req('/api/view');token=v['token'];self.assertIsNone(v['director_handoff'])
  self.assertEqual(req('/api/director-handoff',{'repo':MONOLITH,'revision':revision(),'action':'ART-B'})[0],'400 Bad Request')
  self.assertEqual(req('/api/select',{'repo':MONOLITH})[0],'200 OK')
  self.assertEqual(req('/api/director-handoff',{'repo':MONOLITH,'revision':revision(),'action':'ART-B'},False,scope=MONOLITH)[0],'403 Forbidden')
  self.assertEqual(req('/api/director-handoff',{'repo':MONOLITH,'revision':revision(),'action':'ART-B'},scope=MONOLITH)[0],'200 OK')
  self.assertIsNotNone(req('/api/view',scope=MONOLITH)[1]['director_handoff']['parallel'][0]['manual_record'])
  req('/api/select',{'repo':PILOT});self.assertIsNone(req('/api/director-handoff')[1])
if __name__=='__main__':unittest.main()
