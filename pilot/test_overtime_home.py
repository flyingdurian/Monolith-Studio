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
   if url.endswith('/assets/registry.json'):return json.dumps({'entries':[]})
   return 'checkpoint'
  p=refresh(f);self.assertEqual(p['commit'],sha);self.assertEqual(len(calls),13);self.assertEqual(len(p['roles']),9)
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

 def test_art_and_conditional_refresh(self):
  art=b'approved fixture image';self.assertEqual(read_route('/overtime-art/base.png','','GET',art=art)[0],'404 Not Found')
  self.assertEqual(read_route('/overtime-art/base.png','project=other/repo','GET',art=art)[0],'403 Forbidden')
  self.assertEqual(read_route('/overtime-art/base.png','','POST',art=art)[0],'403 Forbidden')
  self.assertEqual(read_route('/overtime-art/base.png','','GET')[0],'404 Not Found')
  calls=[];sha='b'*40
  def f(url):
   calls.append(url);return json.dumps({'commit':{'sha':sha}})
  status,_,body=read_route('/api/overtime/refresh','since='+sha,'GET',lambda:f)
  self.assertEqual(status,'200 OK');self.assertTrue(json.loads(body)['unchanged']);self.assertEqual(len(calls),1)
  self.assertEqual(read_route('/api/overtime/refresh','since=invalid','GET',lambda:f)[0],'403 Forbidden')
  self.assertEqual(read_route('/api/overtime/refresh','','GET')[0],'503 Service Unavailable')
  self.assertTrue(json.loads(read_route('/api/overtime','','GET')[2])['historical'])
 def test_private_reader_fixed_scope(self):
  from hosted_entry import ReadOnlyGitHub
  from unittest.mock import Mock
  g=ReadOnlyGitHub('test-token');g.opener=Mock()
  for u in ('https://evil.example/','https://raw.githubusercontent.com/'+PROJECT+'/'+'a'*40+'/studio/roles/not-registered.md','https://api.github.com/repos/'+PROJECT+'/issues'):
   with self.assertRaises(ValueError):g.overtime_read(u)
  g.opener.open.assert_not_called()

 def test_grown_status_snapshot(self):
  def f(url):
   if url.endswith('/branches/main'):return json.dumps({'commit':{'sha':'a'*40}})
   if url.endswith('/assets/registry.json'):return json.dumps({'entries':[],'padding':'x'*190000})
   return 'x'*73000 if url.endswith('/STATUS.md') else 'checkpoint'
  self.assertEqual(len(refresh(f)['status']),73000)
  with self.assertRaises(ValueError):refresh(lambda u:json.dumps({'commit':{'sha':'a'*40}}) if u.endswith('/branches/main') else 'x'*524289)

 def test_registered_preview(self):
  import hashlib
  from overtime_assets import project_registry
  raw=b'\x89PNG\r\n\x1a\nfixture';sha='a'*40
  digest=hashlib.sha256(raw).hexdigest();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  file=dict(path='studio/assets/sample.png',storage='published-repo',ref=sha,gitBlob=blob,sha256=digest,bytes=len(raw))
  reg=json.dumps({'entries':[dict(id='sample',owner='AD',files=[file,dict(destination='studio/assets/private.png',storage='pending-binary-transport',sha256=digest,bytes=len(raw))])]})
  calls=[]
  def f(url):
   calls.append(url)
   if url.endswith('/assets/registry.json'):return reg
   if url.endswith('/git/blobs/'+blob):return raw
   raise AssertionError('Unexpected URL')
  q='commit='+sha+'&id=sample&index=0'
  self.assertEqual(read_route('/api/overtime/image',q,'GET',lambda:f),('200 OK','image/png',raw))
  self.assertEqual(len(calls),2)
  self.assertEqual(read_route('/api/overtime/image',q.replace('index=0','index=1'),'GET',lambda:f)[0],'404 Not Found')
  self.assertEqual(len(calls),3)
  self.assertEqual(read_route('/api/overtime/image',q+'&project=other/repo','GET',lambda:f)[0],'403 Forbidden')
  self.assertEqual(read_route('/api/overtime/image',q,'POST',lambda:f)[0],'403 Forbidden')
  self.assertEqual(read_route('/api/overtime/image',q,'GET',lambda:lambda u:reg if u.endswith('.json') else raw+b'x')[0],'404 Not Found')
  with self.assertRaises(ValueError):project_registry(json.dumps({'entries':[{'id':'sample'},{'id':'sample'}]}))

 def test_shared_role_avatar_routes(self):
  data={'base.png':b'base','art-director.png':b'neutral'}
  self.assertEqual(read_route('/overtime-art/art-director.png','','GET',art=data)[0],'404 Not Found')
  import hashlib
  from unittest.mock import patch
  with patch('overtime_home.STAGE_PINS',{'base.png':hashlib.sha256(b'base').hexdigest(),'art-director.png':hashlib.sha256(b'neutral').hexdigest()}):
   self.assertEqual(read_route('/overtime-art/art-director.png','','GET',art=data),('200 OK','image/png',b'neutral'))
   self.assertEqual(read_route('/overtime-art/art-director.png','','GET',art=dict(data,**{'art-director.png':b'renamed rejected'}))[0],'404 Not Found')
   self.assertEqual(read_route('/overtime-art/art-director.png','','GET',art=dict(data,**{'base.png':b'wrong stage'}))[0],'404 Not Found')
  for role in ('technical-artist','ui-ux-designer','environment-equipment-artist','food-character-artist'):
   for suffix in ('.png','-ambient.png'):
    self.assertIsNone(read_route('/overtime-art/'+role+suffix,'','GET',art={role+suffix:b'unaccepted'}))
  self.assertEqual(read_route('/overtime-art/qa-simulation.png','','GET',art=data)[0],'404 Not Found')
  self.assertEqual(read_route('/overtime-art/art-director.png','project=other/repo','GET',art=data)[0],'403 Forbidden')
  self.assertEqual(read_route('/overtime-art/art-director.png','','POST',art=data)[0],'403 Forbidden')
  self.assertIsNone(read_route('/overtime-art/unregistered.png','','GET',art=data))
 def test_shared_avatar_exact_binding(self):
  import hashlib
  from types import SimpleNamespace
  from hosted_entry import OVERTIME_AVATARS,overtime_artwork
  files={'approved-base':b'base'};bays={}
  for role,(bay,source_role,rect,insert) in OVERTIME_AVATARS.items():
   key='stage-'+bay+'-state-neutral';raw=role.encode();files[key]=raw
   bays[bay]=dict(role=source_role,rect=rect,insert=insert,character=role,states={'neutral':dict(asset=key,size=insert[2:],sha256=hashlib.sha256(raw).hexdigest())})
  review=SimpleNamespace(files=files,public={'stage':{'bays':bays}})
  self.assertEqual(set(overtime_artwork(review)),{'base.png'}|{k+'.png' for k in OVERTIME_AVATARS})
  bays['lower-2']['role']='wrong-role'
  with self.assertRaises(ValueError):overtime_artwork(review)

 def test_cached_media_and_dates(self):
  import tempfile,hashlib
  from pathlib import Path
  from overtime_assets import project_registry,preview
  raw=b'fLaC'+b'fixture';sha='a'*40;digest=hashlib.sha256(raw).hexdigest();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  row=dict(id='audio',owner='AU',delivered_at='2026-12-10T12:00:00Z',registered_at='2026-12-10',files=[dict(path='studio/assets/cue.flac',storage='published-repo',ref=sha,gitBlob=blob,sha256=digest,bytes=len(raw))])
  rows=project_registry(json.dumps({'entries':[row]}));self.assertEqual(rows[0]['images'][0]['media'],'audio');self.assertEqual(rows[0]['delivered_at'],'2026-12-10T12:00:00+00:00');self.assertIsNone(rows[0]['registered_at'])
  with tempfile.TemporaryDirectory() as root:
   path=Path(root);(path/digest).write_bytes(raw);snap=dict(project=PROJECT,commit=sha,assets=rows)
   self.assertEqual(preview(None,sha,'audio',0,snapshot=snap,cache=path),('audio/flac',raw))
   with self.assertRaises(ValueError):preview(None,'b'*40,'audio',0,snapshot=snap,cache=path)
   (path/digest).write_bytes(raw+b'x')
   with self.assertRaises(ValueError):preview(None,sha,'audio',0,snapshot=snap,cache=path)

 def test_captured_preview_provenance_and_isolation(self):
  import hashlib,tempfile
  from pathlib import Path
  from overtime_assets import merge_captured,preview
  sha='a'*40;raw=b'\xff\xd8\xfffixture';digest=hashlib.sha256(raw).hexdigest();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  media=dict(index=900,name='review.jpg',media='image',storage='archive-preview',sha256=digest,blob=blob,bytes=len(raw),archive_sha256='c'*64,source_sha256='d'*64,preview_commit=sha)
  from unittest.mock import patch
  pin=patch('overtime_assets.CAPTURED_MEDIA_PINS',{('sample','review.jpg'):(digest,blob,len(raw),'d'*64,'c'*64)});pin.start();self.addCleanup(pin.stop)
  lineage=patch('overtime_assets.CAPTURED_LINEAGE',{'sample':(False,'b'*40,'source.png')});lineage.start();self.addCleanup(lineage.stop)
  capture=patch('overtime_assets.CAPTURE_SNAPSHOT',sha);capture.start();self.addCleanup(capture.stop)
  old=dict(id='sample',source_commit='b'*40,package_sha256='c'*64,registered_at='2026-12-10T11:56:58Z',images=[media])
  snap=dict(project=PROJECT,commit=sha,assets=[old])
  def row(package='c'*64,source='b'*40):return dict(id='sample',source_commit=source,package_sha256=package,images=[])
  self.assertEqual(merge_captured([row()],snap)[0]['images'],[dict(media,source_member='source.png')])
  from overtime_assets import eligible_rows
  self.assertEqual(eligible_rows([old])[0]['images'],[dict(media,source_member='source.png')])
  self.assertNotIn('source_member',media)
  self.assertEqual(eligible_rows([dict(old,images=[dict(media,source_member='wrong.png')])])[0]['images'],[])
  from overtime_assets import eligible_member
  self.assertFalse(eligible_member(row(source='f'*40),media))
  self.assertFalse(eligible_member(row(package='e'*64),media))
  self.assertFalse(eligible_member(row(),dict(media,preview_commit='f'*40)))
  self.assertFalse(eligible_member(row(),dict(media,source_member='wrong.png')))
  self.assertFalse(eligible_member(dict(row(),receipt_only=True),media))
  self.assertEqual(merge_captured([row()],dict(snap,commit='f'*40))[0]['images'],[])
  self.assertEqual(merge_captured([row()],dict(snap,assets=[dict(old,images=[dict(media,source_sha256=None)])]))[0]['images'],[])
  self.assertEqual(merge_captured([row('e'*64)],snap)[0]['images'],[])
  self.assertEqual(merge_captured([row(source='f'*40)],snap)[0]['images'],[])
  self.assertEqual(merge_captured([row(source='f'*40)],snap)[0]['registered_at'],old['registered_at'])
  self.assertEqual(merge_captured([row()],dict(snap,project='other/repo'))[0]['images'],[])
  with tempfile.TemporaryDirectory() as root:
   path=Path(root);(path/digest).write_bytes(raw)
   self.assertEqual(preview(None,sha,'sample',900,snapshot=snap,cache=path),('image/jpeg',raw))
   (path/digest).unlink()
   with self.assertRaises(ValueError):preview(lambda u:(_ for _ in ()).throw(AssertionError('Must never fetch derivative from Git')),sha,'sample',900,snapshot=snap,cache=path)

 def test_motion_and_library_receipt_scope(self):
  from overtime_home import motion_asset
  from overtime_assets import captured_receipts
  self.assertIsNone(motion_asset('lead-developer-ambient.png',{'base.png':b'wrong'}))
  self.assertIsNone(motion_asset('../invalid.png',{}))
  for path in ('/overtime-art/lead-developer.png','/overtime-art/creative-director-ambient.png'):
   self.assertEqual(read_route(path,'','GET',art={})[0],'404 Not Found')
   self.assertEqual(read_route(path,'','POST',art={})[0],'403 Forbidden')
   self.assertEqual(read_route(path,'project=other/repo','GET',art={})[0],'403 Forbidden')
  row=dict(id='library-receipt',package_sha256='a'*64,receipt_only=True)
  snap=dict(project=PROJECT,library_receipts=[row])
  self.assertEqual(captured_receipts([],snap),[dict(row,images=[])])
  self.assertEqual(captured_receipts([dict(package_sha256='a'*64)],snap),[])
  self.assertEqual(captured_receipts([],dict(snap,project='other/repo')),[])
  # Canonical ID wins even for a different package; duplicate receipt IDs/packages fail closed.
  self.assertEqual(captured_receipts([dict(id=row['id'],package_sha256='b'*64)],snap),[])
  self.assertEqual(captured_receipts([],dict(snap,library_receipts=[row,dict(row,package_sha256='b'*64),dict(row,id='other')])),[dict(row,images=[])])
  from overtime_assets import INELIGIBLE_PACKAGES,HELD_MOTION_MEDIA,HELD_ART_MEDIA,HELD_REVIEW_MEDIA,eligible_rows
  self.assertEqual(len(HELD_MOTION_MEDIA),64)
  self.assertEqual(len(HELD_ART_MEDIA),56)
  self.assertEqual(len(HELD_REVIEW_MEDIA),120)
  self.assertIn('73a7d3371a9616f16212b5d87461b7ba04624d4d0b82d95506d9632ce4b87019',INELIGIBLE_PACKAGES)
  self.assertIn('d73af9cc6d0f4995d4b5d16862228f25c901b840a6426fabeb23ed24ae39fd8b',INELIGIBLE_PACKAGES)
  self.assertIn('a83fd4669c744cb0c66060c459f604ac945d0bcc8a67a8e76782100f8fe340f9',INELIGIBLE_PACKAGES)
  self.assertIn('197e3d2129183c70efcb2cf06166d7f6e99e61beb7e6af1d926136c6a7299721',INELIGIBLE_PACKAGES)
  for held in HELD_REVIEW_MEDIA:
   for field in ('sha256','source_sha256','sourceSha256'):
    self.assertEqual(eligible_rows([dict(id='renamed-motion',images=[{field:held}])])[0]['images'],[])
  self.assertEqual(eligible_rows([dict(id='approved-neutral',images=[dict(sha256='584d14450add417a4240890afa7bd5f751247e2ed6ff19093bd80de353d3d506')])])[0]['images'][0]['sha256'],'584d14450add417a4240890afa7bd5f751247e2ed6ff19093bd80de353d3d506')
  valid=dict(index=900,name='review.jpg',storage='archive-preview',archive_sha256='a'*64,source_sha256='d'*64,preview_commit='b'*40,sha256='e'*64,blob='f'*40,bytes=10)
  from unittest.mock import patch
  pin=patch('overtime_assets.CAPTURED_MEDIA_PINS',{(row['id'],'review.jpg'):('e'*64,'f'*40,10,'d'*64,'a'*64)});pin.start();self.addCleanup(pin.stop)
  lineage=patch('overtime_assets.CAPTURED_LINEAGE',{row['id']:(True,None,'source.png')});lineage.start();self.addCleanup(lineage.stop)
  capture=patch('overtime_assets.CAPTURE_SNAPSHOT','b'*40);capture.start();self.addCleanup(capture.stop)
  bound=dict(row,source_commit='c'*40,images=[valid,dict(valid,archive_sha256='e'*64),dict(valid,source_sha256=None),dict(valid,preview_commit=None),dict(valid,sha256='0'*64)])
  captured=captured_receipts([],dict(snap,commit='b'*40,library_receipts=[bound]))[0];self.assertEqual(captured['images'],[dict(valid,source_member='source.png')]);self.assertNotIn('source_commit',captured)
  self.assertEqual(captured_receipts([],dict(snap,commit='f'*40,library_receipts=[bound]))[0]['images'],[])
  from overtime_assets import project_registry
  for held in HELD_REVIEW_MEDIA:
   for field in ('sha256','source_sha256','sourceSha256'):
    reg=dict(entries=[dict(id='renamed-frame',files=[dict(path='studio/renamed.png',**{field:held})])]);self.assertEqual(project_registry(json.dumps(reg))[0]['images'],[])
  for sources in (dict(source_sha256='a'*64,sourceSha256='b'*64),dict(sourceSha256={'bad':'shape'})):
   reg=dict(entries=[dict(id='bad-source',files=[dict(path='studio/a.png',**sources)])]);self.assertEqual(project_registry(json.dumps(reg))[0]['images'],[])
  reg=dict(entries=[dict(id='approved-source',files=[dict(path='studio/a.png',sourceSha256='a'*64)])]);self.assertEqual(project_registry(json.dumps(reg))[0]['images'][0]['source_sha256'],'a'*64)
  blocked=next(iter(INELIGIBLE_PACKAGES));reg=dict(entries=[dict(id='sample',files=[dict(path='studio/a.png',archive_sha256=blocked)])]);self.assertEqual(project_registry(json.dumps(reg))[0]['images'],[])
  for bad in (dict(archive_sha256='e'*64,archiveSha256=blocked),dict(archive_sha256='e'*64,archiveSha256='f'*64),dict(archive_sha256={'bad':'shape'}),dict(archiveSha256='not-a-hash')):
   reg=dict(entries=[dict(id='sample',files=[dict(path='studio/a.png',**bad)])]);self.assertEqual(project_registry(json.dumps(reg))[0]['images'],[])
  self.assertEqual(eligible_rows([dict(row,images=[dict(archive_sha256={'bad':'shape'})])])[0]['images'],[])
  for digest in INELIGIBLE_PACKAGES:
   self.assertEqual(eligible_rows([dict(row,package_sha256=digest)]),[])
   self.assertEqual(captured_receipts([],dict(snap,library_receipts=[dict(row,package_sha256=digest)])),[])
   self.assertEqual(eligible_rows([dict(row,images=[dict(archive_sha256=digest)])])[0]['images'],[])
