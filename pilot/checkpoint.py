"""M1.1 upgrade: preserve existing user state; merge curated evidence separately."""
from engine import Engine,NOW
from protocol11 import candidate_id,candidate_ok,ENUMS
import json,datetime

def upgrade(e,seed):
    e.seed(seed)
    with e.lock,e.db:
        p=e.get(seed['repo'])
        if p.get('baseline_revision')==seed['baseline_revision']:return
        # Never overwrite a director's manually reconciled task on upgrade.
        for t in seed['tasks']:
            old=next((x for x in p['tasks'] if x['id']==t['id']),None)
            if old is None:p['tasks'].append({**t,'at':seed['captured'],'source':'curated GitHub evidence / interpretation'})
            elif 'director local record' not in old.get('source',''):
                old.update(t,at=seed['captured'],source='curated GitHub evidence / interpretation')
        for r in seed['records']:
            e.db.execute('INSERT OR IGNORE INTO records VALUES(?,?,?)',(p['repo'],r['key'],json.dumps(r,sort_keys=True)))
        p.update(build=seed['build'],baseline_revision=seed['baseline_revision'],captured=seed['captured'],candidate_history=seed['candidate_history'],source=seed['source'])
        e.save(p);e.event(p['repo'],'baseline','M1.1 reconciliation: 0.6C reviewed/rejected, ART-005 delivered; manual records preserved')

class Studio(Engine):
    def view(self,repo):
        p=super().view(repo);p.setdefault('poll_seconds',300);p.setdefault('candidate_history',[])
        for t in p['tasks']:
            t.setdefault('dimensions',{});t['eligible']=self.eligible(p,t)
            t['observations']=[r for r in p['records'] if (r.get('kind')=='issue' and r['key']=='issue:'+str(t.get('issue'))) or (r.get('kind')=='pr' and (r.get('title','').startswith('['+t['id']+']'))) or (r.get('kind')=='comment' and r.get('report') and r['report']['work_order']==t.get('work_order',t['id']) and (not t.get('candidate_dependency') or (r['report'].get('candidate') and candidate_id(r['report']['candidate'])==t['candidate_dependency'])))]
        return p
    @staticmethod
    def eligible(p,t):
        if t.get('dimensions',{}).get('readiness') in {'await_delivery','await_review','await_dependency','await_decision','no_action'}:return False
        if t['id']=='QA-004' and p.get('candidate_history'):return False
        requirement=t.get('candidate_dependency')
        if requirement:
            c=next((c for c in p.get('candidate_history',[]) if c['id']==requirement),None)
            if not c or not c.get('delivery_confirmed') or c.get('qa_reviewed'):return False
        return Engine.eligible(p,t)
    def action(self,repo,a):
        op=a.get('op')
        if op not in ('poll','candidate','dimensions','transition'):return super().action(repo,a)
        with self.lock,self.db:
            p=self.get(repo)
            if op=='poll':
                s=a.get('seconds')
                if type(s) is not int or s not in (0,120,300,600,900,1800):raise ValueError('Invalid polling interval')
                p['poll_seconds']=s;self.event(repo,'configuration',f'Polling interval {s}s');self.save(p);return
            if op=='candidate':
                c=a.get('candidate');note=str(a.get('note','')).strip()
                if not candidate_ok(c) or not note:raise ValueError('Exact candidate and evidence required')
                cid=candidate_id(c);history=p.setdefault('candidate_history',[])
                if any(x['id']==cid or (x['candidate']['source_commit']==c['source_commit'] and {z['sha256'] for z in x['candidate']['packages']}=={z['sha256'] for z in c['packages']}) for x in history):raise ValueError('Candidate already recorded; old candidate cannot reactivate QA')
                history.append({'id':cid,'candidate':c,'delivery_confirmed':True,'qa_reviewed':False,'release_gate':'unknown','creative_acceptance':'pending','note':note})
                # Explicitly confirmed delivery only; prepare a separate candidate-specific QA assignment.
                qa=next((t for t in p['tasks'] if t['role']=='qa' and t['id']=='QA-004'),None)
                if qa:
                    p['tasks'].append(dict(id='QA-004-'+cid[:10],role='qa',work_order='QA-004',title='Independent review '+c['version'],issue=qa['issue'],state='ready',deps=[],candidate_dependency=cid,dimensions={'assignment':'ready','readiness':'activate'},note=note,refs=[],at=NOW(),source='director local record'))
                self.event(repo,'candidate',c['version']+' exact delivery recorded; candidate-specific QA available');self.save(p);return
            t=next((x for x in p['tasks'] if x['id']==a.get('id')),None)
            if not t:raise ValueError('Unknown assignment')
            if op=='dimensions':
                d=a.get('dimensions');note=str(a.get('note','')).strip()
                if not isinstance(d,dict) or not d or not note or any(k not in ENUMS or v not in ENUMS[k] for k,v in d.items()):raise ValueError('Invalid dimensions or missing evidence')
                t.setdefault('dimensions',{}).update(d);t.update(note=note[:2000],at=NOW(),source='director local record');
                if 'assignment' in d:t['state']='delivered' if d['assignment']=='completed' else d['assignment']
                if d.get('assignment')=='completed':t['dimensions']['readiness']='no_action'
                self.event(repo,'reconciled',t['id']+' | '+note[:500])
                if t.get('candidate_dependency') and d.get('assignment')=='completed':
                    c=next(x for x in p['candidate_history'] if x['id']==t['candidate_dependency']);c['qa_reviewed']=True
                    if 'release_gate' in d:c['release_gate']=d['release_gate']
                self.save(p);return
            if t.get('dimensions') and a.get('state') in ('validated','integrated','approval','accepted'):raise ValueError('Use independent dimension reconciliation, not legacy progression')
            if a.get('state')=='submitted' and not self.eligible(p,t):raise ValueError('Not actionable for this candidate')
            super().action(repo,a)
            p=self.get(repo);t=next(x for x in p['tasks'] if x['id']==a['id']);d=t.setdefault('dimensions',{});state=a['state']
            if state in ENUMS['assignment']:d['assignment']=state
            if state=='submitted':d['readiness']='no_action'
            if state=='ready':d['readiness']='activate'
            if state=='validated':d['validation_outcome']='pass'
            if state=='integrated':d['integration']='integrated'
            if state=='approval':d['readiness']='await_decision'
            if state=='accepted':d['creative_acceptance']='accepted'
            self.save(p)
