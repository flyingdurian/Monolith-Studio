"""Compose a private static engineering scene from independently verified source batches.
No image rewriting, animation reuse, automatic selection or creative acceptance.
"""
import argparse,json,tempfile
from pathlib import Path
from art_registry import Registry
from art_decisions import check_runtime_pack
from art_intake import require,digest
from scene_pack import ScenePack,png_size

PROJECT='flyingdurian/Monolith-Studio'
SOURCES={
 'mon-art-003-b02-r2':'6d2eeea089439c7772d950492c5a116995523806ead5dcc3254f3a5e98871f5a',
 'mon-art-003-b04-r1':'17152c9928da1cf050a9115db9f6b5f64f164d62c4856691c119e27ed94077cd',
 'mon-art-003-b06-r2':'79ed33b211d6911c2d2e55183e52a2bc98993ae2706b9163c0026f84951434a7',
}
PLACEMENTS={'creative-director':([650,505],'director','Creative Director'),'lead-developer':([1410,500],'lead','Lead Developer'),'kapi':([1110,535],None,'Kapi')}

def compose(registry,out,scale=1.0,sources=None):
    require(type(scale) in (int,float) and .7<=scale<=1.3,'Internal review scale must be 0.7..1.3')
    sources=sources or SOURCES
    verified={}
    for ident,sha in sources.items():
        row,pack=registry.verify(ident,sha)
        require(row['project']==PROJECT and row['assignment']=='MON-ART-003','Wrong source identity')
        verified[row['stage']]=(registry.root(ident),row,pack)
    require(set(verified)=={'occlusion','miniatures','portraits'},'Exactly B02/B04/B06 required')
    env,erow,epack=verified['occlusion'];mini,mrow,_=verified['miniatures'];portraits,prow,_=verified['portraits']
    require(epack and not epack.public['actors'],'Character-free environment required')
    m=json.loads((env/'scene.json').read_text(encoding='utf-8'))
    require(all('frames' not in l for l in m['layers']),'Static layers required')
    minis=json.loads((mini/'miniatures.json').read_text(encoding='utf-8'));ps=json.loads((portraits/'portraits.json').read_text(encoding='utf-8'))
    require(minis.get('static_only') is True,'Static miniature metadata required')
    require({a['id'] for a in minis['assets']}==set(PLACEMENTS),'Expected three identities')
    by_actor={k:{} for k in PLACEMENTS}
    for a in ps['assets']:
        ident,expr=a['actor'],a['expression']
        require(ident in by_actor and expr in ('neutral','concerned','pleased') and expr not in by_actor[ident],'Unknown or duplicate portrait expression')
        by_actor[ident][expr]=a
    require(all('neutral' in v for v in by_actor.values()),'Neutral portrait required for each actor')
    out=Path(out);require(not out.exists(),'Immutable review output exists; use new folder')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.static-review-') as tmp:
        root=Path(tmp)/'scene';root.mkdir();assets=[]
        def copy_asset(a,src,ident):
            data=(src/a['path']).read_bytes()
            require(digest(data)==a['sha256'] and png_size(data)==a['size'],'Source texture mismatch '+ident)
            name='textures/'+ident+'.png';p=root/name;p.parent.mkdir(exist_ok=True);p.write_bytes(data)
            assets.append(dict(id=ident,path=name,size=a['size'],sha256=a['sha256'],filter=a['filter'],license=a.get('license','Personal noncommercial review/integration only; see verified B04 rights'),provenance=a.get('provenance','Exact static B04 miniature; verified source archive')))
        for a in m['assets']:copy_asset(a,env,a['id'])
        actors=[]
        for a in minis['assets']:
            ident=a['id'];pos,role,name=PLACEMENTS[ident];require(a.get('role')==role,'Role mismatch '+ident)
            aid=ident+'-static';copy_asset(a,mini,aid);expressions={}
            for expr,pa in by_actor[ident].items():
                pid=ident+'-'+expr;copy_asset(pa,portraits,pid);expressions[expr]=pid
            actor=dict(id=ident,name=name,position=pos,scale=a['scale']*scale,anchor=a['anchor'],z=0,depth='feet',clips={'idle':{'asset':aid,'frames':[{'rect':[0,0,*a['size']],'ms':1000}],'loop':False}},portraits=expressions)
            if role:actor['role']=role
            actors.append(actor)
        m.update(id='hq-slice-003-static-review-r2-'+str(round(scale*100)),assets=assets,actors=actors,hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]},review_mode='static-internal')
        (root/'scene.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
        pack=ScenePack(root);check_runtime_pack(pack)
        evidence={'project':PROJECT,'assignment':'MON-ART-003','source_archives':sources,'scene_sha256':digest((root/'scene.json').read_bytes()),'texture_hashes':{k:digest(v) for k,v in pack.files.items()},'scale_multiplier':scale,'creative_status':'review-only','motion':'none; one-frame static display','placements':'provisional engineering positions; no navigation or authored hotspots','source_ledger':'PR #6 471ca578fa4a24c44bccbdb192028981fa7c9b5d'}
        (root/'review-evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8');root.rename(out)
    return evidence

def main():
    p=argparse.ArgumentParser();p.add_argument('--store',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--scale',type=float,default=1.0);a=p.parse_args()
    print(json.dumps(compose(Registry(a.store),a.out,a.scale),indent=2))
if __name__=='__main__':main()
