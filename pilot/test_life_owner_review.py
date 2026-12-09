import base64,unittest
from life_owner_review import OwnerReview,PROJECT,Q,markup
SECRET='synthetic-owner-only-12345678901234567890'
class Review(unittest.TestCase):
    def setUp(self):self.app=OwnerReview('https://review.test',SECRET)
    def call(self,path,query='',auth=True,method='GET',host='review.test',scheme='https'):
        env=dict(HTTP_HOST=host,PATH_INFO=path,QUERY_STRING=query,REQUEST_METHOD=method,HTTP_AUTHORIZATION='Basic '+base64.b64encode(('director:'+SECRET).encode()).decode() if auth else '',**{'wsgi.url_scheme':scheme})
        out=[];raw=b''.join(self.app(env,lambda s,h:out.append((s,dict(h)))))
        return *out[0],raw
    def test_owner_scope_and_read_only(self):
        for path,query in [('/',''),('/life-review',Q[1:]),('/life-review/import.js',Q[1:]),('/life-review/app.js',Q[1:])]:
            s,h,b=self.call(path,query);self.assertEqual(s,'200 OK');self.assertEqual(int(h['Content-Length']),len(b));self.assertEqual(h['Cache-Control'],'no-store, private');self.assertIn("connect-src 'none'",h['Content-Security-Policy'])
            self.assertEqual(self.call(path,query,False)[0],'401 Unauthorized')
            self.assertEqual(self.call(path,query,method='POST')[0],'405 Method Not Allowed')
            self.assertEqual(self.call(path,query,host='other.test')[0],'403 Forbidden')
            self.assertEqual(self.call(path,query,scheme='http')[0],'403 Forbidden')
        for query in ('project=other/repo',Q[1:]+'&'+Q[1:],''):
            self.assertEqual(self.call('/life-review',query)[0],'403 Forbidden')
    def test_no_server_asset_or_api(self):
        for path in ('/life-review/base.png','/life-review/manifest.json','/api/home','/api/overtime','/private_runtime/bundle.json','/life-review/../app.py'):
            self.assertEqual(self.call(path,Q[1:])[0],'404 Not Found')
    def test_local_import_markup(self):
        b=markup();self.assertIn(b'id="bundle" type="file"',b);self.assertIn(b'No local assets loaded',b);self.assertIn(b'<div hidden class="scene"',b);self.assertNotIn(b'<form',b);self.assertNotIn(b'<script src="/life-review/app.js',b);self.assertIn(b'<script src="/life-review/import.js',b)
    def test_missing_secret_fails(self):
        with self.assertRaises(ValueError):OwnerReview('https://review.test',None)
