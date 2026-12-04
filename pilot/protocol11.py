"""MSRP 1.1: additive strict parser, independent evidence dimensions, exact candidate identities."""
import re,json,hashlib
HEX64=re.compile(r'^[0-9a-f]{64}$'); HEX40=re.compile(r'^[0-9a-f]{40}$')
FIELDS={'version','project','department','work_order','issue','assignment','validation_outcome','integration','release_gate','creative_acceptance','readiness','candidate','dependencies','deliverables','validation','blockers','next_action','approval_required'}
ENUMS={'assignment':{'unknown','ready','submitted','working','delivered','completed','blocked'},'validation_outcome':{'unknown','not_run','pass','partial','fail'},'integration':{'unknown','not_integrated','partial','integrated','not_applicable'},'release_gate':{'unknown','hold','pass','not_applicable'},'creative_acceptance':{'unknown','pending','rejected','accepted','not_applicable'},'readiness':{'unknown','activate','await_delivery','await_review','await_dependency','await_decision','no_action'}}
def candidate_ok(c):
    return isinstance(c,dict) and set(c)=={'version','source_commit','packages'} and isinstance(c['version'],str) and 0<len(c['version'])<=80 and isinstance(c['source_commit'],str) and HEX40.fullmatch(c['source_commit']) and isinstance(c['packages'],list) and 1<=len(c['packages'])<=20 and all(isinstance(p,dict) and set(p)=={'identity','sha256'} and isinstance(p['identity'],str) and 0<len(p['identity'])<=250 and isinstance(p['sha256'],str) and HEX64.fullmatch(p['sha256']) for p in c['packages']) and len({p['identity'] for p in c['packages']})==len(c['packages'])
def candidate_id(c):
    if not candidate_ok(c):raise ValueError('Exact candidate version, source commit and package hashes required')
    normalized={**c,'packages':sorted(c['packages'],key=lambda p:p['identity'])}
    return hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def parse_v11(x,repo,issue):
    try:
        if not isinstance(x,dict) or set(x)!=FIELDS or x['version']!='1.1' or x['project']!=repo or type(x['issue']) is not int or x['issue']!=issue:return None
        if any(not isinstance(x[k],str) or not x[k].strip() or len(x[k])>2000 for k in ('department','work_order','next_action')):return None
        if any(x[k] not in v for k,v in ENUMS.items()):return None
        if x['candidate'] is not None and not candidate_ok(x['candidate']):return None
        for k in ('deliverables','validation','blockers'):
            if not isinstance(x[k],list) or len(x[k])>50 or any(not isinstance(v,str) or not v.strip() or len(v)>2000 for v in x[k]):return None
        if not isinstance(x['dependencies'],list) or len(x['dependencies'])>50:return None
        for d in x['dependencies']:
            if not isinstance(d,dict) or set(d)!={'work_order','gate','candidate_id'} or not isinstance(d['work_order'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,60}',d['work_order']) or d['gate'] not in ('delivered','validated','integrated','accepted') or (d['candidate_id'] is not None and (not isinstance(d['candidate_id'],str) or not HEX64.fullmatch(d['candidate_id']))):return None
        if type(x['approval_required']) is not bool:return None
        if x['assignment']=='blocked' and not x['blockers']:return None
        if x['assignment'] in ('delivered','completed') and not x['deliverables']:return None
        if x['validation_outcome'] in ('pass','partial','fail') and not x['validation']:return None
        return x
    except (ValueError,TypeError,KeyError):return None
