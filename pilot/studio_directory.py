"""Project-local room inspection. No actor movement, art approval or roster mutation.
A catalog is an explicit offline diagnostic with exact, independently authored packs.
Pending rooms never get synthetic artwork or pretend resident activity.
"""
import hashlib,json,re
from pathlib import Path
from studio_spaces import space_program,recommend_capacity,CAPACITIES
from studio_layout import need,roster,overlaps
from scene_pack import ScenePack,rect
from art_decisions import check_runtime_pack,REJECTED_ENVIRONMENT_TEXTURES
from environment_preflight import preflight
from studio_identity import validate_signs,resolve_signs
from master02 import master_layout

PILOT='flyingdurian/stickman-vancouver'
MONOLITH='flyingdurian/Monolith-Studio'

def planned(project):
    n=len([r for r in roster(project) if r!='director'])
    if n>12:return None
    cap=max(10,recommend_capacity(n)) if project['repo']==PILOT else recommend_capacity(n)
    # Keep the original small shared headquarters, not an invented new room plate.
    if cap==6:return None
    return space_program(project,cap)

def roles_for(program,room):
    if room['kind']=='director-office':return [program['director_role']] if program['director_role'] else []
    if room['kind']=='agent-office':return [s['role'] for s in program['agent_slots'] if s['room']==room['id'] and s['role']]
    return []

def label_for(program,room,project):
    if room['kind']=='agent-office':
        roles=roles_for(program,room)
        return (project['roles'][roles[0]]+' office') if roles else 'Reserved office '+room['id'].split('-')[-1]
    if room['kind']=='common-hub':return 'Floor '+room['floor'].split('-')[-1]+' · common area'
    if room['kind']=='director-office':return 'Creative Director office'
    return room['kind'].replace('-',' ').capitalize()

class RoomCatalog:
    def __init__(self,path):
        path=Path(path).resolve();root=path.parent;m=json.loads(path.read_text(encoding='utf-8'))
        need(isinstance(m,dict) and {'version','project','capacity','slot_roles','rooms'}<=set(m)<={'version','project','capacity','slot_roles','rooms','overviews','preferred_view'} and m['version']=='1.0','room catalog fields/version')
        self.project=m['project'];self.capacity=m['capacity'];self.slot_roles=m['slot_roles'];self.packs={};self.room_pins={};self.by_scene={};self.portals={};self.signage={};self.overviews={};self.preferred_view=m.get('preferred_view','room');need(self.preferred_view in ('room','master'),'catalog preferred view')
        need(isinstance(self.project,str) and self.project!=MONOLITH,'original Monolith headquarters is not replaceable by room catalog')
        need(type(self.capacity) is int and self.capacity in (8,10,12) and (self.project!=PILOT or self.capacity>=10),'approved medium or large capacity required')
        need(isinstance(self.slot_roles,list) and len(self.slot_roles)==self.capacity and all(x is None or isinstance(x,str) for x in self.slot_roles),'exact slot role ledger')
        need(isinstance(m['rooms'],dict) and 1<=len(m['rooms'])<=24,'authored room count')
        total=0;actors=set();roles=set()
        for ident,entry in m['rooms'].items():
            need(isinstance(ident,str) and re.fullmatch('[a-z][a-z0-9-]{0,60}',ident),'room id')
            need(isinstance(entry,dict) and set(entry) in ({'directory','scene_sha256','portals'},{'directory','scene_sha256','portals','identity'}),'room entry fields')
            directory=entry['directory'];need(isinstance(directory,str) and re.fullmatch('[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*',directory),'safe relative room directory')
            folder=(root/directory).resolve();need(folder.is_relative_to(root) and folder.is_dir(),'room directory outside catalog')
            raw=(folder/'scene.json').read_bytes();need(hashlib.sha256(raw).hexdigest()==entry['scene_sha256'],'room scene manifest pin mismatch')
            pack=ScenePack(folder);s=pack.public;check_runtime_pack(pack)
            need(not any(hashlib.sha256(v).hexdigest() in REJECTED_ENVIRONMENT_TEXTURES for v in pack.files.values()),'Rejected ART-H background cannot be repurposed')
            need(pack.project==self.project and s['id'] not in self.by_scene,'cross-project or duplicate scene id')
            need(s['version']=='1.1' and s.get('review_mode')=='static-internal' and not s['walkable'] and not s['navigation']['nodes'] and not s['navigation']['edges'] and not s['hotspots'],'room must be static internal, no movement')
            need(preflight(s)['layout_preflight_pass'],'room requires complete native background rectangle')
            for a in s['actors']:
                actor=a.get('id',a.get('role'));role=a.get('role')
                need(actor not in actors and (role is None or role not in roles),'duplicate actor/role across room scenes')
                actors.add(actor)
                if role:roles.add(role)
            doors=entry['portals'];need(isinstance(doors,list) and len(doors)<=20,'room inspection portal count')
            seen=set();bounds=[]
            for door in doors:
                need(isinstance(door,dict) and set(door)=={'to','rect'} and isinstance(door['to'],str) and door['to']!=ident and door['to'] not in seen and rect(door['rect'],*s['size']),'unique bounded inspection portal')
                need(not any(overlaps(door['rect'],b) for b in bounds+[x['rect'] for x in s.get('review_workstations',[])]),'room inspection portal overlaps another portal or desk')
                seen.add(door['to']);bounds.append(door['rect'])
            self.portals[ident]=doors;self.signage[ident]=validate_signs(entry.get('identity',[]),pack)
            total+=sum(len(x) for x in pack.files.values());need(total<=160*1024*1024,'catalog encoded texture budget')
            self.packs[ident]=pack;self.room_pins[ident]=entry['scene_sha256'];self.by_scene[s['id']]=pack
        overview=m.get('overviews',{})
        need(isinstance(overview,dict) and len(overview)<=2,'floor overview count')
        for floor,entry in overview.items():
            need(isinstance(floor,str) and re.fullmatch('floor-[12]',floor) and isinstance(entry,dict) and {'directory','scene_sha256','regions'}<=set(entry)<={'directory','scene_sha256','regions','pose_previews'},'overview fields')
            directory=entry['directory'];need(isinstance(directory,str) and re.fullmatch('[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*',directory),'safe overview directory')
            folder=(root/directory).resolve();need(folder.is_relative_to(root) and folder.is_dir(),'overview path')
            need(hashlib.sha256((folder/'scene.json').read_bytes()).hexdigest()==entry['scene_sha256'],'overview manifest pin')
            pack=ScenePack(folder);s=pack.public;check_runtime_pack(pack)
            need(not any(hashlib.sha256(v).hexdigest() in REJECTED_ENVIRONMENT_TEXTURES for v in pack.files.values()),'Rejected ART-H background cannot be repurposed')
            need(pack.project==self.project and s['id'] not in self.by_scene and s.get('review_mode')=='static-internal' and not s['actors'] and not s['walkable'] and not s['navigation']['nodes'] and not s['navigation']['edges'] and not s['hotspots'] and 'review_workstations' not in s and 'review_pose' not in s and 'approval_prop' not in s and 'lead_prop' not in s and not s.get('ambient_layers'),'overview must be static character-free inspection plate')
            need(len(s['layers'])==1 and preflight(s)['layout_preflight_pass'],'overview must be one complete native plate')
            regions=entry['regions'];need(isinstance(regions,list) and 1<=len(regions)<=24,'overview regions');seen=set();bounds=[]
            for region in regions:
                need(isinstance(region,dict) and set(region)=={'room','rect'} and isinstance(region['room'],str) and region['room'] not in seen and rect(region['rect'],*s['size']),'unique native overview region')
                need(not any(overlaps(region['rect'],b) for b in bounds),'overview region overlap');seen.add(region['room']);bounds.append(region['rect'])
            total+=sum(len(x) for x in pack.files.values());need(total<=160*1024*1024,'catalog encoded texture budget')
            previews=self._validate_previews(entry.get('pose_previews',[]),pack,regions)
            self.overviews[floor]=dict(pack=pack,regions=regions,pose_previews=previews);self.by_scene[s['id']]=pack

    def _validate_previews(self,previews,pack,regions):
        """Optional independent overview poses, pinned to a real detailed-room pose.
        This is identity/placement evidence only, not perceptual identity certification.
        No room state or physical presence is inferred from the artwork.
        """
        need(isinstance(previews,list) and len(previews)<=12,'overview pose preview count')
        s=pack.public;base=s['layers'][0]['asset'];assets={a['id']:a for a in s['assets']}
        bounds={r['room']:r['rect'] for r in regions};seen=set();used={base}
        hashes={hashlib.sha256(pack.files[base]).hexdigest()}
        for item in previews:
            need(isinstance(item,dict) and set(item)=={'room','actor','role','detail_scene_sha256','detail_pose_sha256','sprite','foreground'},'overview pose preview fields')
            room=item['room'];need(isinstance(room,str) and room in bounds and room in self.packs and room not in seen,'overview pose needs one unique authored room on this floor');seen.add(room)
            detail=self.packs[room];ds=detail.public;pose=ds.get('review_pose');need(pose is not None,'overview pose requires actual independent detailed pose')
            actor=next((a for a in ds['actors'] if a.get('id',a.get('role'))==pose['actor']),None)
            need(actor is not None and isinstance(actor.get('role'),str) and item['actor']==pose['actor'] and item['role']==actor['role'],'overview pose actor/role must match detailed identity')
            need(item['detail_scene_sha256']==self.room_pins[room] and item['detail_pose_sha256']==hashlib.sha256(detail.files[pose['asset']]).hexdigest(),'overview pose requires exact detail manifest and pose pins')
            detail_hashes={hashlib.sha256(raw).hexdigest() for raw in detail.files.values()}
            front=item['foreground'];need(isinstance(front,list) and len(front)<=8,'overview foreground layer count')
            bx,by,bw,bh=bounds[room]
            for layer in [item['sprite'],*front]:
                need(isinstance(layer,dict) and set(layer)=={'asset','rect'} and isinstance(layer['asset'],str) and layer['asset'] in assets and rect(layer['rect'],*s['size']),'overview pose native layer fields')
                ident=layer['asset'];x,y,w,h=layer['rect'];digest=hashlib.sha256(pack.files[ident]).hexdigest()
                need(bx<=x and by<=y and x+w<=bx+bw and y+h<=by+bh,'overview pose layer must stay within mapped room')
                need(assets[ident]['size']==[w,h] and ident not in used and digest not in hashes|detail_hashes,'overview pose requires separate native texture bytes')
                used.add(ident);hashes.add(digest)
        need(set(assets)==used,'overview contains unbound texture assets')
        return previews

    def program(self,project):
        need(project['repo']==self.project,'catalog project mismatch')
        plan=space_program(project,self.capacity)
        need(self.slot_roles==[s['role'] for s in plan['agent_slots']],'catalog slot ledger no longer matches configured roster; reconcile explicitly')
        rooms={r['id']:r for r in plan['rooms']}
        need(set(self.packs)<=set(rooms),'catalog contains unknown room')
        edges={frozenset((e['a'],e['b'])) for e in plan['links']}
        for ident,doors in self.portals.items():
            for door in doors:
                target=door['to'];need(target in self.packs and frozenset((ident,target)) in edges,'portal requires authored room and approved inspection link')
                need(any(x['to']==ident for x in self.portals[target]),'authored doorway requires reciprocal inspection portal')
        for ident,pack in self.packs.items():
            allowed=set(roles_for(plan,rooms[ident]));s=pack.public
            actual={a['role'] for a in s['actors'] if a.get('role')}
            stations={a['role'] for a in s.get('review_workstations',[])}
            need(actual<=allowed and stations<=allowed,'room contains actor or desk belonging to another room')
            # An occupied office has one actual, explicitly authored desk. A vacant
            # office may have furnishings but never a fabricated role or work state.
            need(stations==allowed,'authored office needs its exact assigned workstation region')
            for key,r in [('approval_prop','director'),('lead_prop','lead')]:
                need(key not in s or r in allowed,'attention prop belongs to another room')
            if 'review_pose' in s:
                pose=s['review_pose'];need(len(allowed)==1 and len(s['actors'])==1 and s['actors'][0].get('role') in allowed,'room pose requires exactly its assigned role')
                need(not any(overlaps(pose['region'],d['rect']) for d in self.portals[ident]+self.signage[ident]),'room pose cannot overlap doorway or identity surface')
        for ident,signs in self.signage.items():resolve_signs(signs,project,plan)
        for floor,entry in self.overviews.items():
            need(floor in {f['id'] for f in plan['floors']},'unknown overview floor')
            need({r['room'] for r in entry['regions']}=={r['id'] for r in plan['rooms'] if r['floor']==floor},'overview must map every planned room on its floor exactly once')
            for pose in entry['pose_previews']:
                need(roles_for(plan,rooms[pose['room']])==[pose['role']],'overview pose cannot represent a vacant or differently assigned office')
        return plan


def directory_view(project,catalog=None,room=None):
    plan=catalog.program(project) if catalog else planned(project)
    if plan is None:
        need(room is None,'project has no room directory')
        return None,None
    entries=[];packs=catalog.packs if catalog else {}
    for r in plan['rooms']:
        pack=packs.get(r['id']);entries.append(dict(id=r['id'],floor=r['floor'],kind=r['kind'],label=label_for(plan,r,project),roles=roles_for(plan,r),artwork='review-only' if pack else 'pending',scene_id=pack.public['id'] if pack else None,actor_by_role={a['role']:a.get('id',a['role']) for a in pack.public['actors'] if a.get('role')} if pack else {},desk_roles=[a['role'] for a in pack.public.get('review_workstations',[])] if pack else [],companions=[dict(id=a['id'],name=a.get('name',a['id'])) for a in pack.public['actors'] if not a.get('role')] if pack else []))
    current=room or plan['floors'][0]['hub'];need(current in {r['id'] for r in entries},'unknown room for selected project')
    selected=next(r for r in entries if r['id']==current)
    return dict(project=project['repo'],master02=master_layout(plan),profile=plan['profile'],agent_capacity=plan['agent_capacity'],configured_agents=plan['configured_agents'],vacant_capacity=plan['vacant_capacity'],director_role=plan['director_role'],floors=plan['floors'],rooms=entries,links=plan['links'],current=current,current_floor=selected['floor'],portals=(catalog.portals.get(current,[]) if catalog else []),artwork_rooms=len(packs),default_view=catalog.preferred_view if catalog else 'room',signage=resolve_signs(catalog.signage.get(current,[]),project,plan) if catalog else [],overviews={f:dict(scene_id=x['pack'].public['id'],asset=x['pack'].public['layers'][0]['asset'],size=x['pack'].public['size'],regions=x['regions'],pose_previews=x['pose_previews']) for f,x in catalog.overviews.items()} if catalog else {},physical_layout_verified=False,production_navigation=False,activity_telemetry=False,notice='Room inspection only; pending art is not a physical room or recorded agent activity.'),packs.get(current)


def scoped_layout(project,pack,program_view):
    """A room scene's desk subset is validated against its own residents, not all agents.
    Preserve project-wide roster reporting without claiming other rooms are illustrated here.
    """
    from studio_layout import requirements
    if not pack:return requirements(project)
    scene=pack.public
    if not program_view:return requirements(project,scene)
    local=next(r for r in program_view['rooms'] if r['id']==program_view['current'])
    subset={**project,'roles':{r:project['roles'][r] for r in local['roles']}}
    evidence=requirements(subset,scene)
    result=requirements(project)
    result.update(illustrated_roles=evidence['illustrated_roles'],unillustrated_roles=[r for r in project['roles'] if r not in evidence['illustrated_roles']],workstation_evidence=evidence['workstation_evidence'],companions=evidence['companions'])
    return result
