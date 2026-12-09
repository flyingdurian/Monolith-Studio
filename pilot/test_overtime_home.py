import unittest,json,base64
from overtime_home import PROJECT,ROLES,seed,refresh,read_route
from hosted_runtime import HostedApplication
class OvertimeHome(unittest.TestCase):
 def test_pinned_snapshot(self):
  p=seed();self.assertEqual(p['project'],PROJECT);self.assertEqual([r['id'] for r in p['roles']],ROLES);self.assertEqual(len(ROLES),9)
  self.assertTrue(all(r['checkpoint'].startswith('# ') for r in p['roles']))
  self.assertRegex(p['commit'],r'^[a-f0-9]{40}$')
 def test_refresh_fixed_paths(self):
  calls=[];sha='a'*40
  def f(url):
   calls.append(url)
   if url.startswith('https://api.github.com/'):return json.dumps({'commit':{'sha':sha}})
   return 'checkpoint'
  p=refresh(f);self.assertEqual(p['commit'],sha);self.assertEqual(len(calls),12);self.assertEqual(len(p['roles']),9)
  self.assertTrue(all(u.startswith('https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/') for u in calls[1:]))
 def test_invalid_commit(self):
  with self.assertRaises(ValueError):refresh(lambda u:json.dumps({'commit':{'sha':'../other'}}))
 def test_read_only_scope(self):
  for path in ('/overtime','/api/overtime','/api/overtime/refresh'):
   self.assertEqual(read_route(path,'project=other/repo','GET')[0],'403 Forbidden')
   self.assertEqual(read_route(path,'','POST')[0],'403 Forbidden')
  self.assertIsNone(read_route('/api/home','','GET'))
 def test_protected_no_storage(self):
  class Store:
   def transact(self,*a):raise AssertionError('Overtime cannot access Monolith snapshot')
  app=HostedApplication('https://studio.test','a'*40,['flyingdurian/Monolith-Studio'],Store(),None,None)
  def call(path,auth=True,method='GET',query=''):
   e=dict(HTTP_HOST='studio.test',PATH_INFO=path,REQUEST_METHOD=method,QUERY_STRING=query,**{'wsgi.url_scheme':'https'})
   if auth:e['HTTP_AUTHORIZATION']='Basic '+base64.b64encode(('director:'+'a'*40).encode()).decode()
   s=[];h=[];raw=b''.join(app(e,lambda status,headers:(s.append(status),h.extend(headers))))
   return s[0],dict(h),raw
  self.assertEqual(call('/overtime',False)[0],'401 Unauthorized')
  self.assertEqual(call('/api/overtime',False)[0],'401 Unauthorized')
  status,h,raw=call('/api/overtime');self.assertEqual(status,'200 OK');self.assertEqual(h['Cache-Control'],'no-store, private');self.assertEqual(json.loads(raw)['project'],PROJECT)
  self.assertEqual(call('/overtime')[0],'200 OK');self.assertEqual(call('/api/overtime',method='POST')[0],'403 Forbidden');self.assertEqual(call('/api/overtime',query='project=other/repo')[0],'403 Forbidden')

 def test_host_navigation_metadata(self):
  for path in ('/overtime','/api/overtime'):
   for query in ('utm_source=chatgpt.com','foo=bar','__vercel_path=/overtime','project='+PROJECT+'&foo=bar'):
    self.assertEqual(read_route(path,query,'GET'),read_route(path,'','GET'))
   for query in ('project=','project=other/repo','project='+PROJECT+'&project='+PROJECT,'project='+PROJECT+'&project=other/repo','&'.join('x=1' for _ in range(65))):
    self.assertEqual(read_route(path,query,'GET')[0],'403 Forbidden')
   self.assertEqual(read_route(path,'foo=bar','POST')[0],'403 Forbidden')
