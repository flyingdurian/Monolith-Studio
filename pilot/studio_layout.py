"""Roster-sized physical layout planning, separate from approved scene art.
Geometry-only module plans never create actors, seats in the roster or navigation.
"""
import re, json, argparse
from pathlib import Path

REFERENCE_HEIGHT=210  # provisional native world scale, not an approved sprite
FLOOR_CAPACITY=12
CORRIDOR=96  # provisional planning envelope, not validated gait clearance
LIMIT=4096
ID=re.compile(r'^[a-z][a-z0-9_.-]{0,79}$')

def need(ok,msg):
    if not ok:raise ValueError('Studio layout: '+msg)

def roster(project):
    roles=project.get('roles',{})
    need(isinstance(roles,dict) and all(isinstance(k,str) and ID.fullmatch(k) and isinstance(v,str) and v.strip() for k,v in roles.items()),'valid configured role map required')
    return list(roles)

def validate_review_workstations(project,scene):
    """Exact roster match, independent of how many characters are illustrated."""
    if 'review_workstations' not in scene:return
    need(scene.get('project')==project['repo'],'cross-project workstation layout')
    need(scene.get('review_mode')=='static-internal','stationary review layout required')
    ids=roster(project);stations=scene['review_workstations']
    need(len(stations)==len(ids) and {s['role'] for s in stations}==set(ids),'review workstations must match configured roster exactly')

def requirements(project,scene=None,atelier=None):
    """Read-only project-scoped brief. Illustrated actor != verified workstation."""
    ids=roster(project)
    if scene is not None:
        need(scene.get('project')==project['repo'],'cross-project scene');validate_review_workstations(project,scene)
    actors=(scene or {}).get('actors',[])
    illustrated={a['role'] for a in actors if a.get('role') in ids}
    # Only explicitly validated inspection points count as workstation evidence.
    # Actor presence does not establish a workstation, nor does a static proof establish clearance.
    evidence={}
    if scene and scene.get('review_mode')=='static-internal':
        for key,role in (('approval_prop','director'),('lead_prop','lead')):
            prop=scene.get(key)
            if role in ids and isinstance(prop,dict) and prop.get('hotspot',{}).get('role')==role:
                evidence[role]='hq-desk-inspection'
    if scene and 'review_workstations' in scene:
        evidence.update({s['role']:'integrated-workstation-review' for s in scene['review_workstations']})
    if atelier is not None:
        need(not scene or 'review_workstations' not in scene,'separate atelier incompatible with integrated layout review')
        need(atelier.get('project')==project['repo'],'cross-project atelier')
        need(atelier.get('id')=='art-f-b07-r6-atelier' and atelier.get('role')=='pixel-art' and atelier.get('creative_status')=='review-only' and atelier.get('production_navigation') is False,'invalid atelier evidence')
        if 'pixel-art' in ids:evidence['pixel-art']='isolated-atelier-proof'
    groups=[]
    for start in range(0,len(ids),FLOOR_CAPACITY):
        group=ids[start:start+FLOOR_CAPACITY]
        clusters=[group[i:i+4] for i in range(0,len(group),4)]
        groups.append(dict(id='group-'+str(len(groups)+1),roles=group,workstation_count=len(group),suggested_clusters=clusters,shared_area_required=True))
    return dict(project=project['repo'],reference_human_height=REFERENCE_HEIGHT,configured_workstations=len(ids),illustrated_roles=[r for r in ids if r in illustrated],unillustrated_roles=[r for r in ids if r not in illustrated],workstation_evidence={r:evidence[r] for r in ids if r in evidence},groups=groups,companions=[a['id'] for a in actors if not a.get('role')],physical_layout_verified=False,production_navigation=False,notice='Exact roster allocation; desk inspection and isolated proof are not a verified physical layout or accepted artwork.')

def rect_in(r,w,h):
    return isinstance(r,list) and len(r)==4 and all(type(x)==int for x in r) and r[0]>=0 and r[1]>=0 and r[2]>0 and r[3]>0 and r[0]+r[2]<=w and r[1]+r[3]<=h

def overlaps(a,b):
    return a[0]<b[0]+b[2] and b[0]<a[0]+a[2] and a[1]<b[1]+b[3] and b[1]<a[1]+a[3]

def modules(spec):
    need(isinstance(spec,dict) and spec.get('version')=='1.0' and spec.get('reference_human_height')==REFERENCE_HEIGHT,'module version/common world scale')
    raw=spec.get('modules');need(isinstance(raw,list) and 1<=len(raw)<=32,'module inventory required')
    by_id={}
    for m in raw:
        need(isinstance(m,dict),'module object');ident=m.get('id');size=m.get('size')
        need(isinstance(ident,str) and ID.fullmatch(ident) and ident not in by_id,'unique module id')
        need(isinstance(size,list) and len(size)==2 and all(type(v)==int and 128<=v<=LIMIT for v in size),'native module dimensions');w,h=size
        # All modules connect along their south boundary to the same corridor.
        entry=m.get('south_entry');need(isinstance(entry,list) and len(entry)==2 and all(type(v)==int for v in entry) and 0<=entry[0] and entry[1]>=CORRIDOR and entry[0]+entry[1]<=w,'south entry width/placement')
        st=m.get('stations');need(isinstance(st,list) and len(st)<=FLOOR_CAPACITY and m.get('kind') in ('workroom','shared'),'module kind/stations')
        need(bool(st)==(m['kind']=='workroom'),'shared modules have no workstation slots')
        slots=set();rects=[]
        for s in st:
            need(isinstance(s,dict),'station object');sid=s.get('id');need(isinstance(sid,str) and ID.fullmatch(sid) and sid not in slots,'unique station id');slots.add(sid)
            for key in ('desk','standing'):
                r=s.get(key);need(rect_in(r,w,h),'station bounds')
                need(not any(overlaps(r,p) for p in rects),'overlapping workstation footprints');rects.append(r)
        need(h+CORRIDOR<=LIMIT,'module plus common corridor exceeds scene limit')
        by_id[ident]=m
    need(any(m['kind']=='shared' for m in raw),'shared area module required')
    return by_id

def allocate(project,spec):
    """Exact-capacity packing of author-supplied native module geometry.
    Repeatable modules sit side-by-side, aligned at the south corridor.
    Does not validate art bytes, furniture collision or navigation; outputs planning rects only.
    """
    brief=requirements(project);inventory=modules(spec)
    shared=sorted((m for m in inventory.values() if m['kind']=='shared'),key=lambda m:(m['size'][0],m['id']))[0]
    work=sorted((m for m in inventory.values() if m['kind']=='workroom'),key=lambda m:m['id'])
    floors=[]
    for group in brief['groups']:
        n=group['workstation_count'];cap=LIMIT-shared['size'][0]
        # Exact seat count; keep best fewest-module combination for each width.
        dp=[{} for _ in range(n+1)];dp[0][0]=()
        for count in range(n):
            for width,combo in sorted(dp[count].items()):
                for m in work:
                    nc=count+len(m['stations']);nw=width+m['size'][0]
                    if nc>n or nw>cap:continue
                    cand=combo+(m['id'],);old=dp[nc].get(nw)
                    if old is None or (len(cand),cand)<(len(old),old):dp[nc][nw]=cand
        if not dp[n]:return dict(project=project['repo'],status='module-coverage-missing',missing_group=group['id'],required_seats=n,floors=[],production_navigation=False,physical_layout_verified=False)
        width,combo=min(dp[n].items(),key=lambda z:(len(z[1]),z[0],z[1]))
        chosen=[inventory[i] for i in combo]+[shared];height=max(m['size'][1] for m in chosen);x=0;roles=iter(group['roles']);placements=[]
        for i,m in enumerate(chosen):
            w,h=m['size'];y=height-h;seats=[]
            def translate(r):return [r[0]+x,r[1]+y,r[2],r[3]]
            for s in m['stations']:seats.append(dict(role=next(roles),slot=s['id'],desk=translate(s['desk']),standing=translate(s['standing'])))
            placements.append(dict(instance=group['id']+'-module-'+str(i+1),module=m['id'],rect=[x,y,w,h],south_entry=[x+m['south_entry'][0],height,m['south_entry'][1]],stations=seats));x+=w
        floors.append(dict(id=group['id'],size=[x,height+CORRIDOR],corridor=[0,height,x,CORRIDOR],modules=placements))
    return dict(project=project['repo'],status='geometry-plan-only',floors=floors,physical_layout_verified=False,production_navigation=False,notice='No art, collision, actor or creative acceptance implied.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);p.add_argument('--modules',type=Path);a=p.parse_args();proj=json.loads(a.project.read_text())
    print(json.dumps(allocate(proj,json.loads(a.modules.read_text())) if a.modules else requirements(proj),indent=2))
if __name__=='__main__':main()
