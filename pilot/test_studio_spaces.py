import copy
import unittest
from studio_spaces import space_program,recommend_capacity


def project(n,repo='test/studio',director=True):
    roles={f'agent-{i}':f'Agent {i}' for i in range(n)}
    if director:roles['director']='Creative Director'
    return {'repo':repo,'roles':roles,'tasks':[]}


class SpaceProgram(unittest.TestCase):
    def test_exact_capacities_and_no_phantom_roles(self):
        for n in range(13):
            p=project(n);before=copy.deepcopy(p);r=space_program(p)
            self.assertEqual(r['agent_capacity'],recommend_capacity(n))
            self.assertEqual(r['configured_agents'],n)
            self.assertEqual(r['vacant_capacity'],r['agent_capacity']-n)
            self.assertEqual([x['role'] for x in r['agent_slots'] if x['role']],list(p['roles'])[:-1])
            self.assertTrue(all(x['role'] is None for x in r['agent_slots'] if x['status']=='vacant'))
            self.assertFalse(r['production_navigation']);self.assertFalse(r['activity_telemetry']);self.assertFalse(r['physical_layout_verified']);self.assertEqual(p,before)
    def test_large_rooms_and_director_separate(self):
        for cap in (10,12):
            r=space_program(project(7),cap)
            self.assertEqual([f['office_capacity'] for f in r['floors']],[cap//2]*2)
            self.assertEqual(len([x for x in r['rooms'] if x['kind']=='agent-office']),cap)
            self.assertEqual(len([x for x in r['rooms'] if x['kind']=='director-office']),1)
            self.assertEqual(r['director_role'],'director')
            self.assertTrue({'meeting-room','kitchen','lounge'}<={x['id'] for x in r['rooms']})
            self.assertEqual(next(x['floor'] for x in r['rooms'] if x['id']=='kitchen'),'floor-2')
            self.assertIn({'a':'floor-2-hub','b':'kitchen','mode':'inspection-only'},r['links'])
    def test_all_inspection_links_are_connected_and_not_movement(self):
        for cap in (6,8,10,12):
            r=space_program(project(2),cap);rooms={x['id'] for x in r['rooms']};seen={r['floors'][0]['hub']}
            self.assertEqual(len(rooms),len(r['rooms']))
            for edge in r['links']:
                self.assertTrue({edge['a'],edge['b']}<=rooms);self.assertEqual(edge['mode'],'inspection-only')
            while True:
                size=len(seen)
                for edge in r['links']:
                    if edge['a'] in seen or edge['b'] in seen:seen.update((edge['a'],edge['b']))
                if len(seen)==size:break
            self.assertEqual(seen,rooms)
    def test_small_keeps_shared_scene_and_medium_has_two_wings(self):
        small=space_program(project(4));self.assertEqual(len(small['rooms']),1)
        medium=space_program(project(7));self.assertEqual(len(medium['floors']),1);self.assertEqual(medium['floors'][0]['wings'],[[1,2,3,4],[5,6,7,8]])
    def test_roster_and_scope_are_not_mutated_or_mixed(self):
        a=project(4,'a/a');b=project(7,'b/b');before=copy.deepcopy([a,b])
        self.assertEqual(space_program(a,10)['project'],'a/a');self.assertEqual(space_program(b,10)['project'],'b/b');self.assertEqual([a,b],before)
        no_director=space_program(project(3,director=False));self.assertIsNone(no_director['director_role']);self.assertEqual(no_director['configured_agents'],3)
    def test_no_silent_overcapacity(self):
        for n,cap in ((7,6),(9,8),(11,10),(13,None),(3,5)):
            with self.assertRaises(ValueError):space_program(project(n),cap)

if __name__=='__main__':unittest.main()
