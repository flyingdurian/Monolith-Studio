import unittest
from direction_review import review
G={'nodes':[{'id':'a','position':[0,0]},{'id':'b','position':[100,0]},{'id':'c','position':[100,100]}],'edges':[['a','b'],['b','c']]}
def spec(ident,h,tol=0):return dict(id=ident,heading_deg=h,tolerance_deg=tol,stride_px=42,duration_ms=1200,scale=1)
class HeadingReview(unittest.TestCase):
 def test_no_implicit_reverse_or_turn(self):
  r=review(G,[spec('left',180)]);self.assertEqual(r['directed_edges'],4);self.assertEqual(r['heading_matches'],1);self.assertEqual(r['arcs'][1]['nominal_speed_px_s'],35);self.assertFalse(r['production_navigation'])
 def test_transition_requirements(self):
  r=review(G,[spec('right',0),spec('down',90)]);self.assertEqual(r['heading_matches'],2);self.assertEqual(len(r['unverified_turns']),1);self.assertTrue(r['unverified_turns'][0]['requires_authored_transition'])
 def test_ambiguous_direction_and_bad_spec(self):
  r=review(G,[spec('one',0),spec('two',0)]);self.assertEqual(r['heading_matches'],0);self.assertEqual(r['arcs'][0]['reason'],'ambiguous heading')
  with self.assertRaises(ValueError):review(G,[spec('bad',180,-1)])
 def test_wrap_and_tolerance(self):
  r=review(G,[spec('right',359,2)]);self.assertEqual(r['heading_matches'],1);self.assertAlmostEqual(r['arcs'][0]['nearest_error_deg'],1)
if __name__=='__main__':unittest.main()
