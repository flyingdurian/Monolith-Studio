from test_clock import fixture_time
import tempfile, unittest,json,copy
from pathlib import Path
from checkpoint import Studio,upgrade
from original_checkpoint import apply_m12,seed_monolith,PILOT,MONOLITH,CID,CANDIDATE
class M12(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.e=Studio(Path(self.tmp.name)/'studio.sqlite');upgrade(self.e,json.loads(Path('seed.json').read_text()))
 def tearDown(self):self.e.db.close();self.tmp.cleanup()
 @fixture_time
 def test_migration(self):
  self.e.action(PILOT,dict(op='chat',role='art',url='https://chatgpt.com/c/local-only'));apply_m12(self.e);p=self.e.view(PILOT);self.assertEqual(len(p['candidate_history']),2);self.assertTrue(p['candidate_history'][0]['qa_reviewed']);self.assertEqual(p['candidate_history'][0]['creative_acceptance'],'rejected');self.assertEqual(p['chats']['art'],'https://chatgpt.com/c/local-only');self.assertEqual([t['id'] for t in p['tasks'] if t['eligible']],['QA-004-'+CID[:10]]);self.assertEqual(next(t for t in p['tasks'] if t['id']=='ART-005')['dimensions']['integration'],'partial');apply_m12(self.e);self.assertEqual(len(self.e.view(PILOT)['candidate_history']),2)
 def test_preserve_manual_art(self):
  self.e.action(PILOT,dict(op='refresh',id='ART-005',note='Local evidence'));apply_m12(self.e);self.assertEqual(next(t for t in self.e.view(PILOT)['tasks'] if t['id']=='ART-005')['note'],'Local evidence')
 def test_already_registered_candidate(self):
  self.e.action(PILOT,dict(op='candidate',candidate=copy.deepcopy(CANDIDATE),note='Already recorded'));self.e.action(PILOT,dict(op='transition',id='QA-004-'+CID[:10],state='submitted',note='Already sent'));apply_m12(self.e);p=self.e.view(PILOT);self.assertEqual(len(p['candidate_history']),2);self.assertEqual(len([t for t in p['tasks'] if t.get('candidate_dependency')==CID]),1);self.assertFalse(next(t for t in p['tasks'] if t.get('candidate_dependency')==CID)['eligible'])
 @fixture_time
 def test_own_project(self):
  apply_m12(self.e);seed_monolith(self.e);p=self.e.view(MONOLITH);self.assertEqual(p['tasks'][0]['id'],'MON-ART-001');self.assertTrue(p['tasks'][0]['eligible']);self.assertNotIn('pixel-art',self.e.view(PILOT)['roles']);self.assertEqual(len(self.e.list()),2)
if __name__=='__main__':unittest.main()
