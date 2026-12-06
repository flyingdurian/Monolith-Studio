"""Exact independently reviewed ART-MASTER-LAYER-01 transport, stdlib runtime.
Pins are revision-specific, not creative acceptance or general asset approval.
"""
import hashlib,json,struct
from pathlib import Path

DELIVERY_SHA='20d1bf3283bb3e92c82a4b4948405117059698f258342850afa1d2c82219a894'
MANIFEST_SHA='a8efe93f7b8b966c43b1213261a149acfb40f996178f600efba61c08351932c1'
SOURCE_SHA='a7ea4ab8987891bbf2a4b3b50f0b22284de558831d83a8296b7c100b2c2775a2'
PROOFS={
    'empty':('empty.png','ff9adde9bdcf7caa2e40ff6a6f0694da043ce2cee91644e1746f0f3ce0df6660'),
    'chair':('chair-only.png','5f4e31826b28e2b9f9f4e1565641d5e9c831239511ce3815c64fc5335cfd9df1'),
}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError('ART-MASTER-LAYER-01: '+message)
def read(root,name,digest):
    need(isinstance(name,str) and Path(name).name==name and '/' not in name and '\\' not in name,'unsafe file name')
    p=(root/name).resolve();need(p.parent==root,'file outside layer directory')
    raw=p.read_bytes();need(sha(raw)==digest,'pin mismatch: '+name)
    return raw
def png_size(raw,size,kind):
    need(len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR','PNG header')
    w,h,d,c,compression,filtering,interlace=struct.unpack('>IIBBBBB',raw[16:29])
    need([w,h]==list(size) and d==8 and c==kind and compression==0 and filtering==0 and interlace in (0,1),'native PNG dimensions/mode')
def load_layer01(directory):
    """Only the independently received exact revision can use this prepared path."""
    root=Path(directory).resolve()
    m=json.loads(read(root,'manifest.json',MANIFEST_SHA))
    need(m['version']=='master-02-slice-1' and m['source_sha256']==SOURCE_SHA and m['bay']=='lower-1' and m['rect']==[145,550,280,188],'exact source/crop binding')
    files={}
    def add(id,name,digest,size,kind):
        raw=read(root,name,digest);png_size(raw,size,kind);files[id]=raw
        return dict(asset=id,sha256=digest,size=list(size))
    def layer(key,id,size,kind):
        entry=m['assets'][key];return add(id,entry['file'],entry['sha256'],size,kind)
    native=m['rect'][2:];insert=m['insert'];screens=m['screens']
    layers=dict(clean=layer('clean','slice-clean',native,2),glass=layer('glass','slice-glass',native,6),
                foreground=layer('foreground','slice-foreground',native,6),chair=layer('chair','slice-chair-layer',insert[2:],6),
                screens=[layer('screen-'+str(i),'slice-screen-'+str(i),r[2:],6) for i,r in enumerate(screens,1)])
    empty=add('slice-empty',*PROOFS['empty'],native,2)
    chair=add('slice-chair',*PROOFS['chair'],native,2)
    public=dict(bay=m['bay'],rect=m['rect'],seat=m['seat'],insert=insert,label=m['label'],screens=screens,
                changed_pixels=5,difference_bounds=[17,154,27,159],max_channel_error=1,
                delivery_sha256=DELIVERY_SHA,review_only=True,empty=empty,chair=chair,layers=layers)
    return files,public
