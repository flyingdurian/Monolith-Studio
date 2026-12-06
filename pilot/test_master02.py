import unittest
from studio_spaces import space_program
from master02 import master_layout,PROJECT,BAYS,bounded,intersects

class Master02(unittest.TestCase):
    def test_capacity_scope_and_flex(self):
        for lead_at in range(7):
            roles=['r'+str(i) for i in range(6)]
            roles.insert(lead_at,'lead')
            project={'repo':PROJECT,'roles':{r:r for r in ['director',*roles]}}
            plan=space_program(project,10)
            before=repr(plan)
            m=master_layout(plan)
            self.assertEqual(m['capacity'],10)
            self.assertEqual(m['physical_workstations'],11)
            self.assertEqual(set(m['bays']),set(BAYS))
            self.assertEqual(m['bays']['lead-top'],'office-'+str(lead_at+1))
            self.assertEqual(list(m['bays'].values()).count(None),1)
            self.assertEqual({v for v in m['bays'].values() if v},{s['room'] for s in plan['agent_slots']})
            self.assertEqual(plan['vacant_capacity'],3)
            self.assertEqual(repr(plan),before)
            self.assertFalse(m['elevator']['navigation'])
            self.assertNotIn('meeting-room',m['facilities'].values())
        self.assertIsNone(master_layout(space_program({'repo':'other/project','roles':{'lead':'Lead'}},10)))
        self.assertIsNone(master_layout(space_program({'repo':PROJECT,'roles':{'other':'Other'}},10)))
    def test_native_bounds(self):
        self.assertTrue(bounded([0,0,1672,941],[0,0,1672,941]))
        self.assertFalse(bounded([0,0,1673,941],[0,0,1672,941]))
        self.assertFalse(bounded([True,0,1,1],[0,0,1672,941]))
        self.assertFalse(intersects([0,0,2,2],[2,0,2,2]))
        self.assertTrue(intersects([0,0,2,2],[1,0,2,2]))

if __name__=='__main__':unittest.main()
