import unittest,copy
from studio_layout import requirements,allocate,modules,REFERENCE_HEIGHT

def project(n):return {'repo':'test/studio','roles':{'role-'+str(i):'Role '+str(i) for i in range(n)}}
def module(n):
    return dict(id='room-'+str(n),kind='workroom',size=[300*n,420],south_entry=[0,110],stations=[dict(id='slot-'+str(i),desk=[i*300+30,45,200,90],standing=[i*300+60,180,110,70]) for i in range(n)])
def kit():return dict(version='1.0',reference_human_height=REFERENCE_HEIGHT,modules=[module(n) for n in (1,2,3,4)]+[dict(id='shared',kind='shared',size=[420,380],south_entry=[100,120],stations=[])])
class StudioLayoutTests(unittest.TestCase):
    def test_exact_roster_for_all_sizes(self):
        for n in range(25):
            p=project(n);before=copy.deepcopy(p);r=requirements(p);self.assertEqual(r['configured_workstations'],n)
            self.assertEqual([x for g in r['groups'] for x in g['roles']],list(p['roles']));self.assertTrue(all(g['workstation_count']<=12 for g in r['groups']))
            plan=allocate(p,kit());self.assertEqual(plan['status'],'geometry-plan-only')
            assigned=[s['role'] for f in plan['floors'] for m in f['modules'] for s in m['stations']]
            self.assertEqual(assigned,list(p['roles']));self.assertTrue(all(sum(m['module']=='shared' for m in f['modules'])==1 and max(f['size'])<=4096 for f in plan['floors']))
            self.assertEqual(p,before);self.assertFalse(plan['production_navigation']);self.assertFalse(plan['physical_layout_verified'])
    def test_missing_exact_capacity_fails_closed(self):
        spec=kit();spec['modules']=[module(4),spec['modules'][-1]]
        self.assertEqual(allocate(project(6),spec)['status'],'module-coverage-missing');self.assertEqual(allocate(project(6),spec)['floors'],[])
    def test_scene_roles_not_seats(self):
        p=project(3);r=requirements(p,{'project':p['repo'],'actors':[{'role':'role-0','id':'director'},{'role':'old','id':'old'},{'id':'kapi'}]})
        self.assertEqual(r['illustrated_roles'],['role-0']);self.assertEqual(r['unillustrated_roles'],['role-1','role-2']);self.assertEqual(r['companions'],['kapi']);self.assertFalse(r['physical_layout_verified'])
        with self.assertRaises(ValueError):requirements(p,{'project':'other/project','actors':[]})
    def test_separate_character_and_workstation_evidence(self):
        p={'repo':'flyingdurian/Monolith-Studio','roles':{'director':'Director','lead':'Lead','pixel-art':'Art'}}
        scene={'project':p['repo'],'review_mode':'static-internal','actors':[{'id':'director','role':'director'},{'id':'lead','role':'lead'},{'id':'kapi'}],'approval_prop':{'hotspot':{'role':'director'}},'lead_prop':{'hotspot':{'role':'lead'}}}
        atelier={'id':'art-f-b07-r6-atelier','project':p['repo'],'role':'pixel-art','creative_status':'review-only','production_navigation':False}
        before=copy.deepcopy((p,scene,atelier));r=requirements(p,scene,atelier)
        self.assertEqual(r['illustrated_roles'],['director','lead']);self.assertEqual(r['unillustrated_roles'],['pixel-art']);self.assertEqual(r['workstation_evidence'],{'director':'hq-desk-inspection','lead':'hq-desk-inspection','pixel-art':'isolated-atelier-proof'});self.assertEqual(r['companions'],['kapi']);self.assertFalse(r['physical_layout_verified']);self.assertFalse(r['production_navigation']);self.assertEqual((p,scene,atelier),before)
        self.assertNotIn('pixel-art',requirements(p,scene)['workstation_evidence']);self.assertEqual(requirements(p,{'project':p['repo'],'actors':scene['actors']})['workstation_evidence'],{})
        with self.assertRaises(ValueError):requirements(p,scene,{**atelier,'project':'other/project'})
        with self.assertRaises(ValueError):requirements(p,scene,{**atelier,'production_navigation':True})
        del p['roles']['pixel-art'];self.assertNotIn('pixel-art',requirements(p,scene,atelier)['workstation_evidence'])
    def test_bad_module_geometry(self):
        for change in ('scale','entry','overlap','shared','too-wide'):
            s=kit()
            if change=='scale':s['reference_human_height']=150
            elif change=='entry':s['modules'][0]['south_entry']=[0,30]
            elif change=='overlap':s['modules'][0]['stations'][0]['standing']=[30,45,100,80]
            elif change=='shared':s['modules'].pop()
            else:s['modules'][0]['size']=[5000,420]
            with self.subTest(change=change),self.assertRaises(ValueError):modules(s)
if __name__=='__main__':unittest.main()
