"""Versioned original-art scene contract; validate local assets before serving. No image-generation dependency."""
import hashlib,json,struct,re,math
from pathlib import Path
from engine import REPO
from scene_navigation import validate_nav
ID=re.compile(r'^[a-z][a-z0-9_.-]{0,79}$')

def need(ok,msg):
    if not ok:raise ValueError('Scene manifest: '+msg)
def num(v):return type(v) in (int,float) and math.isfinite(v)
def pair(v):return isinstance(v,list) and len(v)==2 and all(num(x) for x in v)
def rect(v,w,h):return isinstance(v,list) and len(v)==4 and all(type(x)==int for x in v) and 0<=v[0]<w and 0<=v[1]<h and 0<v[2]<=w-v[0] and 0<v[3]<=h-v[1]
def png_size(data):
    need(len(data)>=33 and data[:8]==b'\x89PNG\r\n\x1a\n' and data[12:16]==b'IHDR','PNG required')
    return list(struct.unpack('>II',data[16:24]))

class ScenePack:
    def __init__(self,root):
        root=Path(root).resolve();m=json.loads((root/'scene.json').read_text(encoding='utf-8'));self.files={};self.root=root
        need(m.get('version') in ('1.0','1.1') and isinstance(m.get('project'),str) and REPO.fullmatch(m['project']),'version/project')
        need(isinstance(m.get('id'),str) and ID.fullmatch(m['id']),'scene id')
        size=m.get('size');need(pair(size) and all(type(x)==int and 320<=x<=4096 for x in size),'native dimensions 320..4096');w,h=size
        assets=m.get('assets');need(isinstance(assets,list) and 1<=len(assets)<=128,'asset count');lookup={};total=0;decoded=0
        for a in assets:
            ident=a.get('id');need(isinstance(ident,str) and ID.fullmatch(ident) and ident not in lookup,'unique asset id')
            path=a.get('path');need(isinstance(path,str) and not Path(path).is_absolute(),'relative asset path');p=(root/path).resolve();need(p.is_relative_to(root) and p.suffix.lower()=='.png' and p.is_file(),'asset path/format');size_on_disk=p.stat().st_size;total+=size_on_disk;need(size_on_disk<=24*1024*1024 and total<=96*1024*1024,'asset memory budget')
            data=p.read_bytes();size=png_size(data);need(size==a.get('size') and all(0<x<=8192 for x in size) and size[0]*size[1]<=32*1024*1024,'PNG dimensions');decoded+=size[0]*size[1]*4;need(decoded<=384*1024*1024,'decoded texture budget');need(hashlib.sha256(data).hexdigest()==a.get('sha256'),'SHA-256 mismatch '+ident)
            need(a.get('filter') in ('nearest','linear') and all(isinstance(a.get(k),str) and a[k].strip() for k in ('license','provenance')),'filter and rights/provenance required')
            self.files[ident]=data;lookup[ident]=a
        def inside(p):return pair(p) and 0<=p[0]<=w and 0<=p[1]<=h
        walk=m.get('walkable',[]);need(isinstance(walk,list) and len(walk)<=60 and all(isinstance(poly,list) and 3<=len(poly)<=100 and all(inside(p) for p in poly) for poly in walk),'walkable polygons')
        nav=m.get('navigation',{'nodes':[],'edges':[]});nodes=validate_nav(nav,walk,inside,need)
        layers=m.get('layers');need(isinstance(layers,list) and 1<=len(layers)<=48,'layer count')
        for l in layers:
            need(l.get('asset') in lookup and rect(l.get('rect'),w,h) and num(l.get('z')),'layer asset/rect/z')
            need(num(l.get('opacity',1)) and 0<=l.get('opacity',1)<=1,'layer opacity')
            if 'frames' in l:
                aw,ah=lookup[l['asset']]['size'];fs=l['frames'];need(isinstance(fs,list) and 1<=len(fs)<=120 and all(rect(f.get('rect'),aw,ah) and type(f.get('ms'))==int and 16<=f['ms']<=10000 for f in fs),'layer animation frames')
                need(type(l.get('loop',True))==bool,'layer loop')
        actors=m.get('actors');need(isinstance(actors,list) and len(actors)<=30,'actors');roles=set();ids=set()
        for a in actors:
            role=a.get('role');ident=a.get('id',role)
            need(isinstance(ident,str) and ID.fullmatch(ident) and ident not in ids,'unique actor id');ids.add(ident)
            need((role is None and m['version']=='1.1') or (isinstance(role,str) and ID.fullmatch(role) and role not in roles),'unique actor role or independent NPC')
            if role is not None:roles.add(role)
            need(isinstance(a.get('name',ident),str) and 0<len(a.get('name',ident))<=80,'actor name')
            need(a.get('depth','fixed') in ('fixed','feet'),'actor depth mode')
            need(inside(a.get('position')) and num(a.get('z')) and num(a.get('scale')) and .1<=a['scale']<=8 and pair(a.get('anchor')),'actor transform')
            if 'contact_shadow' in a:
                sh=a['contact_shadow'];need(m['version']=='1.1' and a.get('depth')=='feet' and isinstance(sh,dict) and set(sh)<= {'asset','anchor','offset','scale','opacity'},'contact shadow requires 1.1 feet depth and known fields')
                sid=sh.get('asset');need(isinstance(sid,str) and sid in lookup,'contact shadow asset');sw,shh=lookup[sid]['size'];anchor=sh.get('anchor');offset=sh.get('offset',[0,0]);scale=sh.get('scale',1);opacity=sh.get('opacity',1)
                need(pair(anchor) and 0<=anchor[0]<=sw and 0<=anchor[1]<=shh and pair(offset) and all(abs(v)<=256 for v in offset),'contact shadow anchor/offset')
                need(num(scale) and .1<=scale<=4 and num(opacity) and 0<=opacity<=1,'contact shadow scale/opacity')
                need(sw<=1024 and shh<=1024,'contact shadow texture dimensions')
                need(all(lookup[l['asset']]['sha256']!=lookup[sid]['sha256'] for l in layers),'contact shadow cannot also be a fixed layer (including duplicate bytes)')
            clips=a.get('clips');need(isinstance(clips,dict) and 'idle' in clips and len(clips)<=12,'idle required')
            for name,c in clips.items():
                need(isinstance(name,str) and ID.fullmatch(name) and c.get('asset') in lookup,'clip name/asset');aw,ah=lookup[c['asset']]['size'];frames=c.get('frames');need(isinstance(frames,list) and 1<=len(frames)<=120,'clip frames')
                need(type(c.get('loop',True))==bool,'clip loop')
                if 'stride' in c:need(name=='walk' and c.get('loop',True) and num(c['stride']) and 1<=c['stride']<=2048,'stride requires looping walk clip, 1..2048 native scene pixels')
                for f in frames:
                    need(rect(f.get('rect'),aw,ah) and type(f.get('ms'))==int and 16<=f['ms']<=10000,'frame rect/duration');anchor=f.get('anchor',a['anchor']);need(pair(anchor) and 0<=anchor[0]<=f['rect'][2] and 0<=anchor[1]<=f['rect'][3],'anchor outside frame')
            if 'home' in a or 'destinations' in a:
                need(a.get('home') in nodes and a['position']==nodes[a['home']] and 'walk' in clips,'moving actor requires home node and walk clip')
                ds=a.get('destinations',{});need(isinstance(ds,dict) and len(ds)<=16 and all(isinstance(k,str) and ID.fullmatch(k) and n in nodes for k,n in ds.items()),'actor destinations')
                need(num(a.get('speed',100)) and 10<=a.get('speed',100)<=600,'actor speed')
            portraits=a.get('portraits',{});need(isinstance(portraits,dict) and len(portraits)<=12 and all(isinstance(k,str) and ID.fullmatch(k) and v in lookup for k,v in portraits.items()),'portrait assets')
        hotspots=m.get('hotspots',[]);need(isinstance(hotspots,list) and len(hotspots)<=60,'hotspots')
        for x in hotspots:need(((x.get('role') in roles and 'actor' not in x) or (x.get('actor') in ids and 'role' not in x)) and rect(x.get('rect'),w,h),'hotspot role or actor/rect')
        walk=m.get('walkable',[]);need(isinstance(walk,list) and len(walk)<=60 and all(isinstance(poly,list) and 3<=len(poly)<=100 and all(inside(p) for p in poly) for poly in walk),'walkable polygons')
        # Only sanitized metadata needed by browser; no filesystem paths, credentials or unrelated content.
        self.public=dict(id=m['id'],project=m['project'],size=m['size'],assets=[dict(id=a['id'],size=a['size'],filter=a['filter']) for a in assets],layers=layers,actors=actors,hotspots=hotspots,walkable=walk,navigation=nav,version=m['version'])
        if m.get('review_mode')=='static-internal':
            need(not nodes and not hotspots and all('frames' not in l for l in layers) and all(set(a['clips'])=={'idle'} and len(a['clips']['idle']['frames'])==1 and not a['clips']['idle'].get('loop',True) and 'home' not in a and 'destinations' not in a for a in actors),'static review must be stationary and single-frame')
            self.public['review_mode']='static-internal'
        if 'review_workstations' in m:
            from environment_preflight import preflight
            stations=m['review_workstations']
            need(m.get('review_mode')=='static-internal' and m['version']=='1.1' and not walk and not nav.get('edges',[]), 'workstation layout requires stationary 1.1 review without navigation')
            need(isinstance(stations,list) and 1<=len(stations)<=30,'review workstation count')
            seen=set();bounds=[]
            for s in stations:
                need(isinstance(s,dict) and set(s)=={'role','rect'} and isinstance(s['role'],str) and ID.fullmatch(s['role']) and s['role'] not in seen and rect(s['rect'],w,h),'unique review workstation role/rect')
                x,y,rw,rh=s['rect']
                need(all(x+rw<=a or a+aw<=x or y+rh<=b or b+bh<=y for a,b,aw,bh in bounds),'review workstation rectangles cannot overlap')
                seen.add(s['role']);bounds.append(s['rect'])
            need(roles<=seen,'illustrated roles require corresponding review workstation')
            need(preflight(m)['layout_preflight_pass'],'review workstation layout requires full-frame native background coverage')
            self.public['review_workstations']=stations
        if 'character_review' in m:
            need(m.get('review_mode')=='static-internal' and m['character_review']=='master-scale-diagnostic','character diagnostic requires static internal review');self.public['character_review']=m['character_review']
        prop_hashes=set();prop_rects=[]
        for key,role,state in [('approval_prop','director','pending-review'),('lead_prop','lead','delivery-awaiting-lead-review')]:
            if key not in m:continue
            prop=m[key];need(m.get('review_mode')=='static-internal' and m['version']=='1.1' and isinstance(prop,dict) and set(prop)=={'rect','z','normal',state,'hotspot'},key+' static review only')
            need(rect(prop['rect'],w,h) and num(prop['z']) and prop['normal']!=prop[state],key+' placement')
            variants=[prop[k] for k in ('normal',state)]
            need(all(isinstance(v,str) and v in lookup and lookup[v]['size']==prop['rect'][2:] for v in variants),key+' aligned textures')
            hashes={lookup[v]['sha256'] for v in variants};need(len(hashes)==2 and not hashes&prop_hashes and all(lookup[l['asset']]['sha256'] not in hashes for l in layers),key+' cannot duplicate fixed layer or another prop')
            need(all(lookup[c['asset']]['sha256'] not in hashes for a in actors for c in a['clips'].values()) and all(not a.get('contact_shadow') or lookup[a['contact_shadow']['asset']]['sha256'] not in hashes for a in actors) and all(lookup[v]['sha256'] not in hashes for a in actors for v in a.get('portraits',{}).values()),key+' cannot duplicate actor/shadow/portrait')
            hot=prop['hotspot'];need(isinstance(hot,dict) and set(hot)=={'role','rect'} and hot['role']==role and role in roles and rect(hot['rect'],w,h),key+' role hotspot')
            x,y,pw,ph=prop['rect'];hx,hy,hw,hh=hot['rect'];need(x<=hx and y<=hy and hx+hw<=x+pw and hy+hh<=y+ph,'hotspot must be contained in prop')
            need(all(x+pw<=a or a+aw<=x or y+ph<=b or b+bh<=y for a,b,aw,bh in prop_rects),'static props must not overlap')
            if 'review_workstations' in self.public:
                station=next((s for s in self.public['review_workstations'] if s['role']==role),None)
                need(station is not None,key+' requires matching review workstation')
                sx,sy,sw,sh=station['rect'];need(sx<=hx and sy<=hy and hx+hw<=sx+sw and hy+hh<=sy+sh,key+' hotspot must be within authored workstation')
            prop_hashes.update(hashes);prop_rects.append(prop['rect']);self.public[key]=prop
        if 'ambient_layers' in m:
            ambient=m['ambient_layers'];need(m.get('review_mode')=='static-internal' and m['version']=='1.1' and isinstance(ambient,list) and 1<=len(ambient)<=8,'ambient layers require stationary 1.1 review')
            used={lookup[l['asset']]['sha256'] for l in layers}
            for a in actors:
                used.update(lookup[c['asset']]['sha256'] for c in a['clips'].values());used.update(lookup[v]['sha256'] for v in a.get('portraits',{}).values())
                if a.get('contact_shadow'):used.add(lookup[a['contact_shadow']['asset']]['sha256'])
            for k,states in (('approval_prop',('normal','pending-review')),('lead_prop',('normal','delivery-awaiting-lead-review'))):
                if k in self.public:used.update(lookup[self.public[k][v]]['sha256'] for v in states)
            seen=set()
            for l in ambient:
                need(isinstance(l,dict) and set(l)=={'id','purpose','asset','rect','z','frames'} and isinstance(l['id'],str) and ID.fullmatch(l['id']) and l['id'] not in seen,'ambient identity/fields');seen.add(l['id'])
                need(l['purpose'] in ('window-weather','monitor','lighting','environment') and isinstance(l['asset'],str) and l['asset'] in lookup and rect(l['rect'],w,h) and num(l['z']),'ambient purpose/rect/depth')
                a=lookup[l['asset']];need(a['sha256'] not in used,'ambient texture must be independent');used.add(a['sha256'])
                fs=l['frames'];aw,ah=a['size'];need(isinstance(fs,list) and 2<=len(fs)<=120 and all(isinstance(f,dict) and set(f)=={'rect','ms'} and rect(f['rect'],aw,ah) and f['rect'][2:]==l['rect'][2:] and type(f['ms'])==int and 50<=f['ms']<=10000 for f in fs),'ambient aligned native frames, minimum 50ms')
                need(500<=sum(f['ms'] for f in fs)<=60000,'ambient loop duration')
            self.public['ambient_layers']=ambient
        if 'review_pose' in m:
            pose=m['review_pose']
            need(m['version']=='1.1' and m.get('review_mode')=='static-internal' and not walk and not nodes and not nav.get('edges',[]),'pose comparison requires stationary 1.1 scene')
            need(isinstance(pose,dict) and {'actor','label','region','asset','position','anchor','z','remove_layers','layers'}<=set(pose)<={'actor','label','region','asset','position','anchor','z','remove_layers','layers','empty_default'},'pose comparison fields')
            target=next((a for a in actors if a.get('id',a.get('role'))==pose['actor']),None)
            need(target is not None and isinstance(pose['label'],str) and 1<=len(pose['label'])<=80 and rect(pose['region'],w,h),'pose actor, label and local region')
            rx,ry,rw,rh=pose['region']
            if 'review_workstations' in m:
                stations=self.public['review_workstations']
                need(len(stations)==1 and len(actors)==1 and target.get('role')==stations[0]['role'],'room pose requires one assigned actor and workstation')
                x,y,ww,hh=stations[0]['rect']
                need(x<=rx and y<=ry and rx+rw<=x+ww and ry+rh<=y+hh,'room pose region must be within assigned workstation')
            # Protect original base, dynamic props, other actor identities and all unrelated regions.
            def local(r):
                x,y,ww,hh=r;return rx<=x and ry<=y and x+ww<=rx+rw and y+hh<=ry+rh
            need(isinstance(pose['asset'],str) and pose['asset'] in lookup and pair(pose['position']) and pair(pose['anchor']) and num(pose['z']),'pose asset/anchor/position/depth')
            aw,ah=lookup[pose['asset']]['size'];ax,ay=pose['anchor'];px,py=pose['position']
            need(all(type(n)==int for n in (ax,ay,px,py)) and 0<=ax<=aw and 0<=ay<=ah and local([px-ax,py-ay,aw,ah]),'native pose anchor/placement within local region')
            # An empty-office comparison does not manufacture an unused standing sprite.
            # The single target actor's idle asset is its exact stationary preview, hidden by default.
            empty=pose.get('empty_default',False)
            need(type(empty) is bool,'empty default flag')
            if empty:
                idle=target['clips']['idle']
                need('review_workstations' in m and len(actors)==1 and target.get('role') and
                     target.get('depth','fixed')=='fixed' and target['scale']==1 and
                     target['position']==pose['position'] and target['anchor']==pose['anchor'] and target['z']==pose['z'] and
                     'contact_shadow' not in target and not target.get('portraits') and
                     idle['asset']==pose['asset'] and idle['frames'][0]['rect']==[0,0,aw,ah] and
                     idle['frames'][0].get('anchor',target['anchor'])==pose['anchor'],
                     'empty-office preview requires exact single stationary actor asset and transform')
            used={lookup[l['asset']]['sha256'] for l in layers}
            used.update(lookup[c['asset']]['sha256'] for a in actors for c in a['clips'].values() if not(empty and a is target))
            used.update(lookup[v]['sha256'] for a in actors for v in a.get('portraits',{}).values())
            used.update(lookup[a['contact_shadow']['asset']]['sha256'] for a in actors if 'contact_shadow' in a)
            used.update(prop_hashes)
            used.update(lookup[l['asset']]['sha256'] for l in m.get('ambient_layers',[]))
            need(lookup[pose['asset']]['sha256'] not in used,'pose must be separately authored, not original texture bytes');used.add(lookup[pose['asset']]['sha256'])
            remove=pose['remove_layers'];new=pose['layers']
            need(isinstance(remove,list) and len(remove)<=8 and all(isinstance(x,str) for x in remove) and len(set(remove))==len(remove),'local furniture removal list')
            for ident in remove:
                found=[l for l in layers if l['asset']==ident]
                need(len(found)==1 and found[0]['z']>min(l['z'] for l in layers) and local(found[0]['rect']),'only unique local non-base furniture may be replaced')
            need(isinstance(new,list) and len(new)<=12,'local pose layers count')
            for l in new:
                need(isinstance(l,dict) and set(l)=={'asset','rect','z'} and isinstance(l['asset'],str) and l['asset'] in lookup and rect(l['rect'],w,h) and local(l['rect']) and num(l['z']),'local pose layer fields/placement')
                a=lookup[l['asset']];need(a['size']==l['rect'][2:] and a['sha256'] not in used,'native independent pose layer');used.add(a['sha256'])
            need(not remove or bool(new),'removed furniture needs authored replacement layers')
            self.public['review_pose']=pose
        self.project=m['project']
