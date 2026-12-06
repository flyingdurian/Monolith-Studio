import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_reset
from art_decisions import apply_art_decisions,check_runtime_pack,DECISIONS,PROJECT,HELD_ARCHIVES,motion_hold
from art_registry import disposition
from direction_c import apply_direction_c

class ArtDecisions(unittest.TestCase):
 def setUp(self):
  self.t=test_reset.Reset();self.t.setUp();self.e=self.t.e;apply_direction_c(self.e)
 def tearDown(self):self.t.tearDown()
 def task(self):return next(t for t in self.e.view(PROJECT)['tasks'] if t['id']=='MON-ART-003')
 def test_rejected_scenes_blocked(self):
  for d in DECISIONS.values():
   with self.assertRaises(ValueError):check_runtime_pack(SimpleNamespace(project=PROJECT,public={'id':d['scene']},files={}))
  check_runtime_pack(SimpleNamespace(project=PROJECT,public={'id':'hq-slice-003-batch01'},files={}))
 def test_reused_texture_blocked(self):
  import hashlib
  raw=b'exact synthetic rejected bytes'
  with patch('art_decisions.REJECTED_TEXTURES',{hashlib.sha256(raw).hexdigest()}):
   with self.assertRaises(ValueError):check_runtime_pack(SimpleNamespace(project=PROJECT,public={'id':'renamed'},files={'renamed':raw}))
 def test_decisions_independent_of_intake_and_idempotent(self):
  p=self.e.get(PROJECT);t=next(t for t in p['tasks'] if t['id']=='MON-ART-003');sha=next(iter(DECISIONS));t['partial_art_receipts']={sha:{'creative_status':'review-only'}};self.e.save(p)
  apply_art_decisions(self.e);a=self.task();apply_art_decisions(self.e);b=self.task()
  self.assertEqual(a,b);self.assertEqual(b['partial_art_receipts'][sha]['creative_status'],'rejected');self.assertEqual(b['art_dispositions'],DECISIONS)
  self.assertFalse(b['eligible']);self.assertEqual(b['dimensions']['creative_acceptance'],'pending');self.assertEqual(b['dimensions']['readiness'],'await_delivery')
 def test_review_holds_distinct_from_rejection(self):
  for sha in HELD_ARCHIVES:
   row=disposition({'archive_sha256':sha,'scene':None})
   self.assertEqual(row['creative_status'],'review-only');self.assertTrue(row['runtime_hold']);self.assertFalse(row['review_selectable'])
  raw=b'historical candidate'
  import hashlib
  with patch('art_decisions.HELD_TEXTURES',{hashlib.sha256(raw).hexdigest()}):
   with self.assertRaises(ValueError):check_runtime_pack(SimpleNamespace(project=PROJECT,public={'id':'renamed'},files={'a':raw}))
  a={'id':'kapi','clips':{'idle':{'frames':[{}]}}}
  self.assertFalse(motion_hold([a]));self.assertTrue(motion_hold([a],2))
  a['clips']['idle']['frames'].append({})
  self.assertTrue(motion_hold([a]));self.assertFalse(motion_hold([{'id':'companion','clips':a['clips']}],2))
  with self.assertRaises(ValueError):check_runtime_pack(SimpleNamespace(project=PROJECT,public={'id':'new-review','actors':[a]},files={}))
 def test_manual_submission_preserved(self):
  self.e.action(PROJECT,dict(op='transition',id='MON-ART-003',state='submitted',note='Manual activation fixture'))
  apply_art_decisions(self.e);t=self.task();self.assertEqual(t['state'],'submitted');self.assertEqual(t['note'],'Manual activation fixture');self.assertEqual(t['art_dispositions'],DECISIONS)
if __name__=='__main__':unittest.main()
