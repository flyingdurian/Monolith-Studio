"""Reusable identity surfaces in a native room review. No HTML, remote resources or inferred activity."""
import re
from scene_pack import rect
from studio_layout import need, overlaps

# Values are resolved from current project and room program; exact original patches
# are allowed only while their recorded binding matches. On a different project
# the clean plate is retained and a new text label/mark can be supplied.
KINDS={'project-name','project-mark','room-title','office-number','office-title','floor-number','floor-title','office-range','role-title','room-label','office-word','floor-to','work-heading','office-role','floor-heading','floor-wing'}
STYLES={'gold','glass','paper','screen'}
ROOM_KINDS={'room-title','office-number','office-title','role-title','room-label','work-heading','office-role'}
FLOOR_KINDS={'floor-number','floor-title','office-range','floor-to','floor-heading','floor-wing'}

def validate_signs(signs,pack):
    need(isinstance(signs,list) and len(signs)<=80,'identity overlay count')
    s=pack.public; assets={a['id']:a for a in s['assets']}; seen=[]; ids=set()
    used={l['asset'] for l in s['layers']}|{l['asset'] for l in s.get('ambient_layers',[])}
    for a in s['actors']:
        used.update(c['asset'] for c in a['clips'].values());used.update(a.get('portraits',{}).values())
        if a.get('contact_shadow'):used.add(a['contact_shadow']['asset'])
    if s.get('review_pose'):
        used.add(s['review_pose']['asset']);used.update(l['asset'] for l in s['review_pose']['layers'])
    for prop in ('approval_prop','lead_prop'):
        if s.get(prop):used.update(v for v in s[prop].values() if isinstance(v,str) and v in assets)
    for sign in signs:
        need(isinstance(sign,dict) and set(sign)=={'id','kind','target','rect','style','baseline','patch'},'identity overlay fields')
        k=sign['kind']; ident=sign['id']; target=sign['target']; r=sign['rect']; patch=sign['patch']; baseline=sign['baseline']
        need(isinstance(ident,str) and re.fullmatch('[a-z][a-z0-9-]{0,70}',ident) and ident not in ids,'unique identity surface id');ids.add(ident)
        need(k in KINDS and sign['style'] in STYLES and rect(r,*s['size']),'identity overlay kind/style/native bounds')
        need((k in ROOM_KINDS|FLOOR_KINDS and isinstance(target,str) and re.fullmatch('[a-z][a-z0-9-]{0,60}',target)) or (k not in ROOM_KINDS|FLOOR_KINDS and target is None),'identity overlay target')
        need(isinstance(baseline,str) and len(baseline)<=160,'identity baseline')
        need((patch is None and baseline=='') or (isinstance(patch,str) and patch in assets and assets[patch]['size']==r[2:] and patch not in used),'identity patch must be an independent native texture')
        need(not any(overlaps(r,b) for b in seen),'identity surfaces overlap');seen.append(r)
        if patch:used.add(patch)
    return signs

def identity_value(sign,project,plan):
    k,t=sign['kind'],sign['target']; rooms={r['id']:r for r in plan['rooms']}; floors={f['id']:f for f in plan['floors']}
    if k=='project-name':return project['name']
    if k=='project-mark':return project['repo']
    if k=='office-word':return 'Office'
    if k in ROOM_KINDS:
        need(t in rooms,'identity refers to unknown room'); r=rooms[t];n=t.split('-')[-1]; role=next((s['role'] for s in plan['agent_slots'] if s['room']==t),None) if r['kind']=='agent-office' else plan['director_role'] if r['kind']=='director-office' else None
        if k in ('office-number','office-title','office-role'):
            need(r['kind']=='agent-office' and n.isdigit(),'office label must reference agent office')
            return n.zfill(2) if k=='office-number' else n.zfill(2)+' / '+(project['roles'][role] if role else 'Reserved') if k=='office-role' else 'Office '+n.zfill(2)
        if k=='role-title':return project['roles'][role] if role else 'Reserved'
        if k=='work-heading':return 'Recorded work'
        if k=='room-title' and r['kind']=='common-hub':return 'Studio reception' if r['floor']=='floor-1' else 'Collaboration hub'
        if k=='room-label' or k=='room-title':
            return project['roles'][role]+' office' if role and r['kind']=='agent-office' else 'Reserved office '+n.zfill(2) if r['kind']=='agent-office' else 'Creative Director office' if r['kind']=='director-office' else r['kind'].replace('-',' ').title()
    need(t in floors,'identity refers to unknown floor'); n=t.split('-')[-1]
    if k=='floor-number':return n+'F'
    if k=='floor-to':return 'To '+n+'F'
    if k=='floor-title':return 'Development hub' if n=='1' else 'Collaboration hub'
    if k=='floor-wing':return 'Studio wing'
    if k=='floor-heading':return ('Development hub' if n=='1' else 'Collaboration hub')+' — '+n+'F'
    slots=[int(s['id'].split('-')[-1]) for s in plan['agent_slots'] if s['floor']==t]
    return 'Offices '+str(min(slots)).zfill(2)+' – '+str(max(slots)).zfill(2)

def resolve_signs(signs,project,plan):
    result=[]
    for s in signs:
        value=identity_value(s,project,plan)
        original=s['patch'] if value==s['baseline'] else None
        result.append(dict(id=s['id'],rect=s['rect'],style=s['style'],asset=original,text='' if s['kind']=='project-mark' else value,kind=s['kind']))
    return result
