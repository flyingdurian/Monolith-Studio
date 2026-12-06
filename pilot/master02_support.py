"""Exact lower-2 screen/empty support receipt; not a seated character pack."""
import json
from pathlib import Path
from master02 import PROJECT,SOURCE_SHA,require
from master02_layer01 import read,png_size

MANIFEST_SHA='c53a498d72b3a710f833cd3b5b506b797398f69341aebf3cd32c4f2a75d8bc6c'
DELIVERY_SHA='660290dfe8315e1e7615e3fa7f419269e39f78557f01da8ab2bf86dbcd8f328f'
RECT=[445,550,280,188]
SCREEN_RECTS=[[59,69,80,44],[143,69,77,43]]

def load_support(directory):
    root=Path(directory).resolve()
    m=json.loads(read(root,'preflight.json',MANIFEST_SHA))
    require(m['status']=='supporting-art-only-not-seated-manifest' and m['project']==PROJECT and m['source_sha256']==SOURCE_SHA and m['bay']=='lower-2' and m['room']=='office-2' and m['role']=='art','support exact scope')
    require(m['rect']==RECT and m['states']=={} and m['occlusion']=='not-yet-authored' and [s['rect'] for s in m['screens']]==SCREEN_RECTS,'support geometry/no character')
    files={}
    def add(key,entry,size,kind):
        raw=read(root,entry['file'],entry['sha256']);png_size(raw,size,kind);files[key]=raw
        return dict(asset=key,sha256=entry['sha256'],size=list(size))
    empty=add('seated-empty',m['empty'],m['rect'][2:],2)
    screens=[dict(rect=s['rect'],**add('seated-screen-'+str(i),s['asset'],s['rect'][2:],6)) for i,s in enumerate(m['screens'],1)]
    public={k:m[k] for k in ('project','source_sha256','bay','room','role','rect')}
    public.update(version='master-02-support-1',support_only=True,delivery_sha256=DELIVERY_SHA,manifest_sha256=MANIFEST_SHA,review_only=True,activity_telemetry=False,empty=empty,screens=screens,states={})
    return files,public
