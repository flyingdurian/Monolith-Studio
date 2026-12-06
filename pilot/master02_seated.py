"""Master 02 combined seated-character/chair review contract.
The overlay is authored in the final bay camera, with glass/foreground occlusion
already resolved. Explicit review only; no inferred occupancy or work telemetry.
"""
import json,re
from pathlib import Path
from master02 import PROJECT,SOURCE_SHA,SIZE,BAYS,bounded,intersects,digest,require
from master02_layer01 import read,png_size

STATES=('neutral','focused','reviewing','blocked','break','delivery-ready','success')
IDENT=re.compile(r'^[a-z][a-z0-9-]{0,63}$')
HEX=re.compile(r'^[0-9a-f]{64}$')
FIRST_BAY='lower-2'
FIRST_RECT=[445,550,280,188]

def valid_id(value):return isinstance(value,str) and IDENT.fullmatch(value) is not None
def valid_hash(value):return isinstance(value,str) and HEX.fullmatch(value) is not None

def load_seated(manifest_path,expected_sha):
    require(valid_hash(expected_sha),'explicit seated manifest SHA256 required')
    path=Path(manifest_path).resolve();root=path.parent
    raw=path.read_bytes();require(digest(raw)==expected_sha,'seated manifest pin')
    require(len(raw)<=65536,'seated manifest size')
    m=json.loads(raw)
    require(isinstance(m,dict) and set(m)=={'version','project','source_sha256','bay','room','role','character','rect','insert','seat','empty','screens','states','occlusion'},'seated manifest fields')
    require(m['version']=='master-02-seated-1' and m['project']==PROJECT and m['source_sha256']==SOURCE_SHA,'seated source/project')
    require(m['occlusion']=='pre-resolved' and m['bay'] in BAYS and all(valid_id(m[k]) for k in ('room','role','character')),'seated identity/occlusion')
    require(bounded(m['rect'],[0,0,*SIZE]),'seated bay bounds')
    require(m['bay']!=FIRST_BAY or m['rect']==FIRST_RECT,'first seated bay exact native crop')
    local=[0,0,*m['rect'][2:]]
    insert=m['insert'];seat=m['seat']
    require(bounded(insert,local),'seated insert bounds')
    require(isinstance(seat,list) and len(seat)==2 and all(type(v) is int for v in seat) and insert[0]<=seat[0]<insert[0]+insert[2] and insert[1]<=seat[1]<insert[1]+insert[3],'seated anchor')
    screens=m['screens'];states=m['states']
    require(isinstance(screens,list) and len(screens) in (0,2),'zero or two screen overlays')
    require(all(isinstance(s,dict) and set(s)=={'rect','asset'} and bounded(s['rect'],local) for s in screens),'screen placement')
    require(not screens or not intersects(screens[0]['rect'],screens[1]['rect']),'screen overlap')
    require(isinstance(states,dict) and 'neutral' in states and set(states)<=set(STATES),'known named states and neutral required')
    files={};names=set();hashes=set()
    def add(key,entry,size,kind):
        require(isinstance(entry,dict) and set(entry)=={'file','sha256'} and valid_hash(entry['sha256']),'seated asset entry')
        name=entry['file'];h=entry['sha256']
        require(isinstance(name,str) and name.endswith('.png') and name not in names and h not in hashes,'distinct seated PNGs')
        data=read(root,name,h);require(len(data)<=8*1024*1024,'seated texture size')
        png_size(data,size,kind);names.add(name);hashes.add(h);files[key]=data
        return dict(asset=key,sha256=h,size=list(size))
    empty=add('seated-empty',m['empty'],local[2:],2)
    screen_entries=[dict(rect=s['rect'],**add('seated-screen-'+str(i),s['asset'],s['rect'][2:],6)) for i,s in enumerate(screens,1)]
    state_entries={state:add('seated-state-'+state,states[state],insert[2:],6) for state in STATES if state in states}
    require(sum(map(len,files.values()))<=32*1024*1024,'seated pack byte budget')
    public={k:m[k] for k in ('project','source_sha256','bay','room','role','character','rect','insert','seat','occlusion')}
    public.update(version=m['version'],manifest_sha256=expected_sha,review_only=True,activity_telemetry=False,empty=empty,screens=screen_entries,states=state_entries)
    return files,public

def binding_matches(pack,directory):
    if not isinstance(directory,dict) or directory.get('project')!=pack['project']:return False
    master=directory.get('master02') or {}
    if master.get('source_sha256')!=pack['source_sha256'] or (master.get('bays') or {}).get(pack['bay'])!=pack['room']:return False
    matches=[r for r in directory.get('rooms',[]) if r.get('id')==pack['room']]
    return len(matches)==1 and matches[0].get('kind')=='agent-office' and matches[0].get('roles')==[pack['role']]

def validate_native_art(manifest_path,expected_sha,approved_source):
    """Lead-side pixel gate; never executed by a standard-library review launcher."""
    from io import BytesIO
    from PIL import Image,ImageChops
    from master02 import read_source
    files,p=load_seated(manifest_path,expected_sha);_,source=read_source(approved_source)
    def image(entry):
        with Image.open(BytesIO(files[entry['asset']])) as im:
            im.load();return im.copy()
    empty=image(p['empty']);x,y,w,h=p['rect']
    diff=ImageChops.difference(empty,source.crop((x,y,x+w,y+h)))
    report=dict(changed_pixels=sum(any(v) for v in diff.getdata()),difference_bounds=diff.getbbox(),states={})
    for state,entry in p['states'].items():
        im=image(entry);require(im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),'seated state needs transparent and opaque pixels')
        report['states'][state]=im.getchannel('A').getbbox()
    for entry in p['screens']:
        im=image(entry);require(im.mode=='RGBA' and im.getchannel('A').getextrema()[1]>0,'empty screen texture')
    return report

def compose_native(files,pack,state=None,screens=True):
    """Independent offline comparison. No separately drawn chair or runtime occlusion."""
    from PIL import Image
    from io import BytesIO
    def image(entry):
        with Image.open(BytesIO(files[entry['asset']])) as im:return im.convert('RGBA')
    canvas=image(pack['empty'])
    if screens:
        for s in pack['screens']:canvas.alpha_composite(image(s),tuple(s['rect'][:2]))
    if state is not None:
        require(state in pack['states'],'state artwork absent')
        canvas.alpha_composite(image(pack['states'][state]),tuple(pack['insert'][:2]))
    return canvas
