import unittest,tempfile,json
from pathlib import Path
from test_scene import fixture
from scene_pack import ScenePack
from test_reset import Reset
from direction_c import apply_direction_c,CANDIDATE
from original_checkpoint import PILOT,MONOLITH
from protocol11 import candidate_id
class Direction(unittest.TestCase):
 def test_reconciliation(self):
  t=Reset();t.setUp()
  try:
   t.e.action(MONOLITH,dict(op='chat',role='pixel-art',url='https://chatgpt.com/c/private-test'))
   apply_direction_c(t.e);apply_direction_c(t.e);m=t.e.view(MONOLITH);p=t.e.view(PILOT)
   self.assertEqual(m['chats']['pixel-art'],'https://chatgpt.com/c/private-test')
   self.assertEqual({x['id'] for x in m['tasks'] if x['eligible']},{'MON-ART-003'})
   self.assertEqual(next(x for x in m['tasks'] if x['id']=='MON-ART-002')['issue'],3)
   self.assertEqual(next(x for x in m['tasks'] if x['id']=='MON-ART-003')['issue'],4)
   q=next(x for x in p['tasks'] if x.get('candidate_dependency')==candidate_id(CANDIDATE))
   self.assertEqual(q['state'],'submitted');self.assertFalse(q['eligible'])
   self.assertTrue(any(x['id']=='ART-007' and x['eligible'] for x in p['tasks']))
  finally:t.tearDown()
 def test_nav_and_npc(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);m=fixture(root);m['version']='1.1';m['walkable']=[[[0,0],[800,0],[800,900],[0,900]],[[800,700],[1600,700],[1600,900],[800,900]]]
   m['navigation']={'nodes':[{'id':'home','position':[400,650]},{'id':'turn','position':[400,800]},{'id':'work','position':[1200,800]}],'edges':[['home','turn'],['turn','work']]}
   a=m['actors'][0];a.update(home='home',destinations={'working':'work'},depth='feet');a['clips']['walk']=a['clips']['idle'];m['actors'].append(dict(id='companion',name='Original companion fixture',position=[550,700],anchor=[64,128],scale=1,z=100,clips={'idle':a['clips']['idle']},portraits={'neutral':'portrait'}));m['hotspots'].append(dict(actor='companion',rect=[500,550,100,150]));(root/'scene.json').write_text(json.dumps(m))
   self.assertEqual(ScenePack(root).public['actors'][1]['id'],'companion')
   m['navigation']['edges'].append(['home','work']);(root/'scene.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):ScenePack(root)
if __name__=='__main__':unittest.main()
