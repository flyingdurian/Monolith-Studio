import io,json,unittest
from pathlib import Path
from urllib.parse import urlencode
import test_reset
from test_scene import fixture,png
from scene_pack import ScenePack
from launch import create_app
import hashlib
class Scope(unittest.TestCase):
 def setUp(self):
  self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e
  root=Path(self.t.tmp.name);packs={}
  for i,repo in enumerate((test_reset.PILOT,test_reset.MONOLITH)):
   folder=root/('pack'+str(i));m=fixture(folder);m['project']=repo
   # Distinct bytes for same scene and asset IDs in two projects.
   b=(folder/'base.png').read_bytes()+bytes([i]);(folder/'base.png').write_bytes(b);m['assets'][0]['sha256']=hashlib.sha256(b).hexdigest();(folder/'scene.json').write_text(json.dumps(m));packs[repo]=ScenePack(folder)
  self.app=create_app(self.e,packs);self.token=self.req('/api/view')[1]['token']
 def tearDown(self):self.t.tearDown()
 def req(self,path,repo=None,data=None,token=True,query=None):
  raw=json.dumps(data).encode() if data is not None else b'';status=[];headers=[]
  env={'PATH_INFO':path,'QUERY_STRING':query if query is not None else urlencode({'project':repo}) if repo else '', 'REQUEST_METHOD':'POST' if data is not None else 'GET','HTTP_HOST':'127.0.0.1:19001','HTTP_ORIGIN':'http://127.0.0.1:19001','HTTP_X_MONOLITH_TOKEN':getattr(self,'token','') if token else '', 'CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw)}
  result=b''.join(self.app(env,lambda s,h:(status.append(s),headers.extend(h))));return int(status[0].split()[0]),json.loads(result) if dict(headers)['Content-Type']=='application/json' else result
 def test_project_selection_has_no_global_side_effect(self):
  p,m=test_reset.PILOT,test_reset.MONOLITH
  self.assertEqual(self.req('/api/view',m)[1]['project']['repo'],m);self.assertEqual(self.req('/api/view',p)[1]['project']['repo'],p)
  default=self.req('/api/view')[1]['project']['repo'];self.req('/api/select',m,{'repo':m});self.assertEqual(self.req('/api/view')[1]['project']['repo'],default)
  self.assertEqual(self.req('/api/view',query='project=&project=x')[0],400);self.assertEqual(self.req('/api/view','unknown/repo')[0],400)
 def test_asset_scope_same_identifiers(self):
  path='/scene-assets/test-pack/base';a=self.req(path,test_reset.PILOT);b=self.req(path,test_reset.MONOLITH);self.assertEqual((a[0],b[0]),(200,200));self.assertNotEqual(a[1],b[1]);self.assertEqual(self.req(path,'unknown/repo')[0],404)
 def test_write_scope_and_read_isolation(self):
  p,m=test_reset.PILOT,test_reset.MONOLITH
  before=self.e.get(p);self.assertEqual(self.req('/api/action',p,{'repo':m,'op':'seen'})[0],400);self.assertEqual(self.req('/api/action',m,{'repo':m,'op':'seen'},False)[0],403)
  self.assertEqual(self.req('/api/action',m,{'repo':m,'op':'seen'})[0],200);self.assertEqual(self.e.get(p),before);self.assertIsNone(self.req('/api/director-handoff',p)[1]);self.assertEqual(self.req('/api/art-registry',p)[1]['project'],p)

 def test_manual_director_dispatch_receipt_is_scoped_and_idempotent(self):
  p,m=test_reset.PILOT,test_reset.MONOLITH
  before=self.e.get(p);other=self.e.get(m)
  data={'repo':p,'op':'director_dispatch_receipt','role':'lead','prompt':'Verify current canonical evidence before continuing.'}
  self.assertEqual(self.req('/api/action',m,data)[0],400)
  self.assertEqual(self.req('/api/action',p,data,False)[0],403)
  self.assertEqual(self.req('/api/action',p,{**data,'role':'director'})[0],400)
  self.assertEqual(self.req('/api/action',p,{**data,'role':'unknown'})[0],400)
  self.assertEqual(self.req('/api/action',p,data)[0],200)
  self.assertEqual(self.req('/api/action',p,data)[0],200)
  after=self.e.get(p)
  self.assertEqual(after['tasks'],before['tasks'])
  self.assertEqual(after['roles'],before['roles'])
  self.assertEqual(self.e.get(m),other)
  receipts=self.req('/api/view',p)[1]['project']['director_dispatch_receipts']
  self.assertEqual(len(receipts),1)
  self.assertEqual(receipts[0]['state'],'director-reported-sent')
  self.assertEqual(receipts[0]['prompt'],data['prompt'])

 def test_director_sync_rejects_unbound_or_nonprivate_mode(self):
  with self.assertRaises(ValueError):create_app(self.e,offline=True,director_sync=True)
  with self.assertRaises(ValueError):create_app(self.e,director_sync=True)

 def test_director_sync_manual_scoped_read_only(self):
  from master03_review import Master03Review,MASTER_SHA
  p,m=test_reset.PILOT,test_reset.MONOLITH
  # Synthetic metadata only: this stdlib API test does not need image decoding.
  review=Master03Review.__new__(Master03Review);review.files={}
  review.public=dict(project=p,source_sha256=MASTER_SHA,seated=dict(project=p,source_sha256=MASTER_SHA,bay='lower-2',room='office-2',role='art'))
  calls=[];fail=[False]
  def fetch(repo,path):
   calls.append((repo,path))
   if fail[0]:raise ValueError('synthetic refresh failure')
   if path.startswith('issues?'):return [{'number':999,'title':'Synthetic read-only observation','html_url':'https://github.com/'+repo+'/issues/999','state':'open','updated_at':'2026-12-07T00:00:00Z'}]
   return []
  self.app=create_app(self.e,offline=True,master02_review=review,director_sync=True,fetch=fetch)
  self.token=self.req('/api/view',p)[1]['token']
  self.assertTrue(self.req('/api/view',p)[1]['repository_sync'])
  self.assertEqual(calls,[])
  other=self.e.get(m);data={'repo':p}
  self.assertEqual(self.req('/api/sync',m,data)[0],400)
  self.assertEqual(self.req('/api/sync',p,data,False)[0],403)
  self.assertEqual(self.req('/api/sync',data=data)[0],400)
  self.assertEqual(calls,[])
  self.assertEqual(self.req('/api/sync',p,data)[0],200)
  self.assertEqual(len(calls),4)
  self.assertTrue(all(repo==p for repo,path in calls))
  records=self.req('/api/view',p)[1]['project']['records']
  self.assertEqual([r['key'] for r in records],['issue:999'])
  fail[0]=True
  self.assertNotEqual(self.req('/api/sync',p,data)[0],200)
  view=self.req('/api/view',p)[1]['project']
  self.assertEqual(view['records'],records)
  self.assertIn('synthetic refresh failure',view['sync_error'])
  self.assertEqual(self.e.get(m),other)
