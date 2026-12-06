"""Exact verified R2 neutral-screen review. Standalone chair is deliberately omitted."""
import json
from pathlib import Path
from master02_layer01 import read,png_size
from master02 import SOURCE_SHA,require
MANIFEST_SHA='941fb43f50f2d50f2df1ec27e35661beb3e92b097c87d5164e93eff654e34cfd'
DELIVERY_SHA='a547f801ab22e2ea2a8c22609911e53e393d6a26acb6394f2b50a537b704ad32'
PROOFS={'empty':('empty.png','ff9adde9bdcf7caa2e40ff6a6f0694da043ce2cee91644e1746f0f3ce0df6660'),'neutral':('neutral-only.png','867b194bbbd4e05101d20fe333675625ca43207365837d2ee20a6c4baa54e613')}
def load_r2_screens(directory):
    root=Path(directory).resolve();m=json.loads(read(root,'manifest.json',MANIFEST_SHA))
    require(m['source_sha256']==SOURCE_SHA and m['bay']=='lower-1' and m['rect']==[145,550,280,188],'R2 exact scope')
    files={}
    def add(key,name,h,size,kind):
        raw=read(root,name,h);png_size(raw,size,kind);files[key]=raw
        return dict(asset=key,sha256=h,size=list(size))
    def layer(key,id,size,kind):
        a=m['assets'][key];return add(id,a['file'],a['sha256'],size,kind)
    native=m['rect'][2:]
    layers=dict(clean=layer('clean','slice-clean',native,2),glass=layer('glass','slice-glass',native,6),foreground=layer('foreground','slice-foreground',native,6),screens=[layer('screen-'+str(i),'slice-screen-'+str(i),rect[2:],6) for i,rect in enumerate(m['screens'],1)])
    public=dict(bay=m['bay'],rect=m['rect'],seat=m['seat'],insert=m['insert'],label=m['label'],screens=m['screens'],changed_pixels=5,difference_bounds=[17,154,27,159],delivery_sha256=DELIVERY_SHA,review_only=True,screen_only=True,layers=layers)
    for key,(name,h) in PROOFS.items():public[key]=add('slice-'+key,name,h,native,2)
    return files,public
