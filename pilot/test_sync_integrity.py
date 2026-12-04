import unittest,tempfile,json
from pathlib import Path
from checkpoint import Studio,upgrade
from engine import github
ROOT=Path(__file__).parent
class SyncIntegrity(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.e=Studio(Path(self.tmp.name)/'db');seed=json.loads((ROOT/'seed.json').read_text());upgrade(self.e,seed);self.repo=seed['repo']
 def tearDown(self):self.e.db.close();self.tmp.cleanup()
 def test_missing_known_issue_recovered(self):
  calls=[]
  def fetch(r,p):
   calls.append(p)
   if p.startswith('issues/') and p.split('/')[-1].isdigit(): 
    n=int(p.split('/')[1]);return dict(number=n,title='Known exact issue',html_url='https://github.com/'+r+'/issues/'+str(n),state='open')
   return []
  fetch.supports_issue_lookup=True;self.e.sync(self.repo,fetch);v=self.e.view(self.repo)
  expected={t['issue'] for t in v['tasks'] if t.get('issue')};self.assertTrue(expected);self.assertEqual({int(r['key'].split(':')[1]) for r in v['records'] if r['kind']=='issue'},expected);self.assertEqual(set(v['sync_diagnostics']['missing_known_issues']),expected);self.assertEqual(v['sync_phase'],'complete')
 def test_invalid_recovery_preserves_cache(self):
  before=self.e.view(self.repo)['records']
  def fetch(r,p):return dict(number=-1) if p.startswith('issues/') and p.split('/')[-1].isdigit() else []
  fetch.supports_issue_lookup=True
  with self.assertRaises(ValueError):self.e.sync(self.repo,fetch)
  v=self.e.view(self.repo);self.assertEqual(v['records'],before);self.assertEqual(v['sync_phase'],'failed');self.assertTrue(v['sync_error'].startswith('issues/'))
if __name__=='__main__':unittest.main()
