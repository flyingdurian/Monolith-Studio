"""Approved master 02: scoped allocation and offline native asset intake.
No private pixels in Git, no inference of physical presence or work.
"""
import hashlib
import json
from pathlib import Path

PROJECT='flyingdurian/stickman-vancouver'
SOURCE_SHA='a7ea4ab8987891bbf2a4b3b50f0b22284de558831d83a8296b7c100b2c2775a2'
SOURCE_RGB_SHA='e9f52b43a6db00a8ccb98c67b9371b802f6fbc32986ea49de32df89396cefd19'
SIZE=(1672,941)
BAYS=('lead-top',)+tuple(f'lower-{i}' for i in range(1,6))+tuple(f'upper-{i}' for i in range(1,6))

def require(ok,message):
    if not ok:raise ValueError(message)

def master_layout(plan):
    """Map physical bays to existing logical office IDs, never modify the plan."""
    if plan['project']!=PROJECT or plan['agent_capacity']!=10:return None
    slots=plan['agent_slots']
    lead=[s for s in slots if s['role']=='lead']
    if len(slots)!=10 or len(lead)!=1:return None
    lead=lead[0]
    mapping={'lead-top':lead['room']}
    for i,s in enumerate(slots):
        mapping[BAYS[i+1]]=None if s is lead else s['room']
    return dict(version='master-02',project=PROJECT,source_sha256=SOURCE_SHA,size=list(SIZE),
                capacity=10,physical_workstations=11,bays=mapping,
                director='director-office',
                facilities={'lower-hub':'floor-1-hub','reception':None,'kitchen':'kitchen',
                            'vending':None,'upper-hub':'floor-2-hub','lounge':'lounge',
                            'gaming':'floor-2-break-area'},
                elevator=dict(visible_stops=['lower-hub','upper-hub'],private_stop='unverified',
                              navigation=False),
                activity_telemetry=False,physical_layout_verified=False)

def bounded(rect, bounds):
    if not isinstance(rect,list) or len(rect)!=4 or any(type(v) is not int for v in rect):return False
    x,y,w,h=rect; a,b,c,d=bounds
    return w>0 and h>0 and a<=x and b<=y and x+w<=a+c and y+h<=b+d

def intersects(a,b):
    return a[0]<b[0]+b[2] and b[0]<a[0]+a[2] and a[1]<b[1]+b[3] and b[1]<a[1]+a[3]

def digest(raw):return hashlib.sha256(raw).hexdigest()

def read_pinned(root,entry,mode,expected):
    from PIL import Image
    from io import BytesIO
    require(isinstance(entry,dict) and set(entry)=={'file','sha256'},'asset fields')
    name=entry['file'];require(isinstance(name,str) and Path(name).name==name and name.endswith('.png'),'flat PNG filename')
    path=(root/name).resolve();require(path.parent==root,'asset path outside delivery')
    raw=path.read_bytes();require(digest(raw)==entry['sha256'],'asset digest mismatch')
    require(len(raw)<=20*1024*1024,'asset too large')
    with Image.open(BytesIO(raw)) as im:
        require(im.format=='PNG' and im.mode==mode and im.size==expected,'asset format/mode/native size')
        im.verify()
    with Image.open(BytesIO(raw)) as im:return im.copy()

def validate_slice(root,manifest,source_path):
    """One native production bay, offline only. Returns empty recomposition.
    A matching empty image is necessary, not proof of believable occupied glass.
    """
    from PIL import Image,ImageChops
    root=Path(root).resolve();_,source=read_source(source_path)
    require(isinstance(manifest,dict) and set(manifest)=={'version','source_sha256','bay','rect','seat','insert','label','screens','assets'},'slice fields')
    require(manifest['version']=='master-02-slice-1' and manifest['source_sha256']==SOURCE_SHA,'slice revision')
    require(manifest['bay'] in BAYS,'unknown bay')
    r=manifest['rect'];require(bounded(r,[0,0,*SIZE]),'bay bounds')
    require(manifest['bay']!='lower-1' or r==[145,550,280,188],'lower-1 exact native intake crop')
    x,y,w,h=r; local=[0,0,w,h]
    insert=manifest['insert'];label=manifest['label'];screens=manifest['screens']
    require(bounded(insert,local) and bounded(label,local),'insert/label bounds')
    seat=manifest['seat'];require(isinstance(seat,list) and len(seat)==2 and all(type(v) is int for v in seat) and insert[0]<=seat[0]<insert[0]+insert[2] and insert[1]<=seat[1]<insert[1]+insert[3],'seat anchor outside insert')
    require(isinstance(screens,list) and len(screens)==2 and all(bounded(v,local) for v in screens) and not intersects(*screens),'two distinct screen bounds')
    require(not any(intersects(label,v) for v in [insert,*screens]),'label overlaps insert or screens')
    assets=manifest['assets'];require(isinstance(assets,dict) and set(assets)=={'clean','glass','foreground','chair','screen-1','screen-2'},'exact layer set')
    require(len({a['file'] for a in assets.values()})==len(assets) and len({a['sha256'] for a in assets.values()})==len(assets),'independent assets required')
    clean=read_pinned(root,assets['clean'],'RGB',(w,h)).convert('RGBA')
    glass=read_pinned(root,assets['glass'],'RGBA',(w,h))
    front=read_pinned(root,assets['foreground'],'RGBA',(w,h))
    chair=read_pinned(root,assets['chair'],'RGBA',(insert[2],insert[3]))
    neutral_screens=[]
    for i,screen in enumerate(screens,1):
        overlay=read_pinned(root,assets[f'screen-{i}'],'RGBA',tuple(screen[2:]))
        require(overlay.getchannel('A').getextrema()[1]>0,'empty screen overlay')
        neutral_screens.append((screen,overlay))
    alpha=glass.getchannel('A');require(alpha.getextrema()[0]==0 and sum(alpha.histogram()[1:255])>0,'glass requires transparent and partially transmitting pixels')
    require(chair.getchannel('A').getextrema()==(0,255),'independent transparent chair')
    require(front.getchannel('A').getextrema()==(0,255),'independent opaque foreground with transparency')
    empty=Image.alpha_composite(Image.alpha_composite(clean,glass),front).convert('RGB')
    original=source.crop((x,y,x+w,y+h))
    diff=ImageChops.difference(empty,original)
    return dict(empty=empty,changed_pixels=sum(1 for v in diff.getdata() if any(v)),difference_bounds=diff.getbbox(),chair=chair,glass=glass,foreground=front,clean=clean,neutral_screens=neutral_screens)

def occupied_preview(result,insert,character=None,neutral_monitors=True):
    """Static art proof only; character is an independently supplied RGBA insert."""
    from PIL import Image
    canvas=result['clean'].copy()
    if neutral_monitors:
        for screen,overlay in result['neutral_screens']:canvas.alpha_composite(overlay,tuple(screen[:2]))
    canvas.alpha_composite(result['chair'],tuple(insert[:2]))
    if character is not None:
        require(character.mode=='RGBA' and character.size==tuple(insert[2:]),'character native insert size')
        canvas.alpha_composite(character,tuple(insert[:2]))
    return Image.alpha_composite(Image.alpha_composite(canvas,result['glass']),result['foreground'])


def source_bytes(path):
    """Exact approved source pin permits reference display without Pillow."""
    import struct
    raw=Path(path).read_bytes()
    require(digest(raw)==SOURCE_SHA,'approved source file pin')
    require(len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR','approved source PNG header')
    width,height,depth,kind,compression,filtering,interlace=struct.unpack('>IIBBBBB',raw[16:29])
    require((width,height)==SIZE and depth==8 and kind==2 and compression==0 and filtering==0 and interlace in (0,1),'approved source native RGB header')
    return raw

def read_source(path):
    """Pin the exact bytes and decode those same bytes, not a second file read."""
    from PIL import Image
    from io import BytesIO
    raw=source_bytes(path)
    with Image.open(BytesIO(raw)) as im:
        require(im.format=='PNG' and im.mode=='RGB' and im.size==SIZE,'approved source dimensions')
        require(digest(im.tobytes())==SOURCE_RGB_SHA,'approved RGB pin')
        return raw,im.copy()

class Master02Review:
    """Explicit offline master reference and optional native bay comparison.
    Public metadata never exposes a local path. Bytes are retained only in memory.
    No character/role asset or live activity is implied by a chair-only proof.
    """
    project=PROJECT
    def __init__(self,source_path,slice_manifest=None,layer01=None,screens_r2=None,seated=None,seated_sha=None,seated_support=None):
        require(sum(x is not None for x in (slice_manifest,layer01,screens_r2))<=1,'choose only one legacy or screen review')
        require(bool(seated)==bool(seated_sha),'seated manifest and explicit SHA required together')
        require(not (seated and seated_support),'choose seated pack or supporting art, not both')
        from io import BytesIO
        raw=source_bytes(source_path)
        self.files={'approved-base':raw}
        self.public=dict(project=PROJECT,version='master-02-review-1',size=list(SIZE),
                         source_sha256=SOURCE_SHA,base='approved-base',slice=None,
                         activity_telemetry=False,production_navigation=False)
        if screens_r2 is not None:
            from master02_screens_r2 import load_r2_screens
            files,public=load_r2_screens(screens_r2)
            self.files.update(files);self.public['slice']=public
        if seated_support is not None:
            from master02_support import load_support
            files,public=load_support(seated_support)
            self.files.update(files);self.public['support']=public
        if seated is not None:
            from master02_seated import load_seated
            files,public=load_seated(seated,seated_sha)
            self.files.update(files);self.public['seated']=public
        if layer01 is not None:
            from master02_layer01 import load_layer01
            files,public=load_layer01(layer01)
            self.files.update(files);self.public['slice']=public
        if slice_manifest is not None:
            path=Path(slice_manifest).resolve();manifest=json.loads(path.read_text(encoding='utf-8'))
            result=validate_slice(path.parent,manifest,source_path)
            require(manifest['bay']=='lower-1','only bounded lower-1 intake authorized')
            def put(name,im):
                out=BytesIO();im.save(out,format='PNG');data=out.getvalue()
                self.files[name]=data
                return dict(asset=name,sha256=digest(data),size=list(im.size))
            self.public['slice']=dict(bay=manifest['bay'],rect=manifest['rect'],insert=manifest['insert'],
                seat=manifest['seat'],label=manifest['label'],screens=manifest['screens'],
                changed_pixels=result['changed_pixels'],difference_bounds=result['difference_bounds'],
                empty=put('slice-empty',result['empty']),
                chair=put('slice-chair',occupied_preview(result,manifest['insert'])),
                layers=dict(clean=put('slice-clean',result['clean']),glass=put('slice-glass',result['glass']),
                    foreground=put('slice-foreground',result['foreground']),chair=put('slice-chair-layer',result['chair']),
                    screens=[put('slice-screen-'+str(i),im) for i,(_,im) in enumerate(result['neutral_screens'],1)]))
    def view(self,project,directory=None):
        if project!=self.project:return None
        from copy import deepcopy
        from master02_seated import binding_matches
        out=deepcopy(self.public)
        for key in ('seated','support'):
            if out.get(key) and not binding_matches(out[key],directory):out.pop(key)
        return out
    def asset(self,project,key,directory=None):
        if project!=self.project:return None
        if key.startswith('seated-'):
            from master02_seated import binding_matches
            pack=self.public.get('seated') or self.public.get('support')
            if not pack or not binding_matches(pack,directory):return None
        return self.files.get(key)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path);parser.add_argument('source',type=Path)
    args=parser.parse_args()
    result=validate_slice(args.manifest.parent,json.loads(args.manifest.read_text()),args.source)
    print(json.dumps({k:result[k] for k in ('changed_pixels','difference_bounds')}))
