"""Scope and integrity regression using intentionally synthetic images only."""
import base64,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode
from hosted_runtime import HostedApplication
from life_review import LifeReview,PROJECT
from life_review_fixture import synthetic
SECRET='synthetic-qa-only-12345678901234567890'
Q=urlencode({'project':PROJECT})
class NoStore:
    def transact(self,*a):raise AssertionError('Review must never touch storage')
class Review(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.pin=synthetic(self.root)
        with patch('life_review.MANIFEST_PIN',self.pin):self.review=LifeReview(self.root)
        self.app=HostedApplication('https://review.test',SECRET,[PROJECT],NoStore(),None,None,life_review=self.review)
    def call(self,path,query=Q,auth=True,method='GET'):
        env=dict(HTTP_HOST='review.test',PATH_INFO=path,REQUEST_METHOD=method,QUERY_STRING=query,HTTP_AUTHORIZATION='Basic '+base64.b64encode(('director:'+SECRET).encode()).decode() if auth else '',**{'wsgi.url_scheme':'https'})
        out=[];b=b''.join(self.app(env,lambda s,h:out.append((s,dict(h)))))
        return *out[0],b
    def paths(self):return ['/life-review','/life-review/app.js']+['/life-review/'+k for k in self.review.files]
    def test_protected_resources(self):
        for p in self.paths():
            s,h,b=self.call(p);self.assertEqual(s,'200 OK');self.assertEqual(h['Cache-Control'],'no-store, private');self.assertEqual(int(h['Content-Length']),len(b))
            self.assertEqual(self.call(p,auth=False)[0],'401 Unauthorized')
            for q in ('','project=other/repo',Q+'&'+Q):self.assertEqual(self.call(p,q)[0],'403 Forbidden')
            self.assertEqual(self.call(p,method='POST')[0],'403 Forbidden')
    def test_excluded_project_denies_every_resource(self):
        self.app=HostedApplication('https://review.test',SECRET,['flyingdurian/Overtime-Restaurant'],NoStore(),None,None,life_review=self.review)
        for p in self.paths():
            self.assertEqual(self.call(p)[0],'403 Forbidden')
            self.assertEqual(self.call(p,auth=False)[0],'401 Unauthorized')
    def test_mount_off(self):
        self.app.life_review=None;self.assertEqual(self.call('/life-review')[0],'404 Not Found')
    def test_default_private_pin_rejects_fixture(self):
        with self.assertRaises(ValueError):LifeReview(self.root)
    def test_corrupt_or_missing_asset(self):
        with patch('life_review.MANIFEST_PIN',self.pin):
            p=self.root/'lead.png';p.write_bytes(p.read_bytes()+b'x')
            with self.assertRaises(ValueError):LifeReview(self.root)
            p.unlink()
            with self.assertRaises(FileNotFoundError):LifeReview(self.root)
    def test_unknown_asset(self):
        self.assertEqual(self.call('/life-review/unknown.png')[0],'404 Not Found')
