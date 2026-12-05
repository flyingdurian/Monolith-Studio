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
 'mon-art-003-b06-r3':'ad56439ac0d9a27b1e2048ef67ee9117f3a95ee508aa6a0c8a7a5a4a2f34805a',
 'mon-art-003-b07-r1':'816115bdfe1bb9eb5768165b4ad1c7cb057bf07981ae801a2012a881fdb3b71a',
}
APPROVAL_SOURCE={'mon-art-003-b07-r3':'526cb89d9bb66015b5af31978eeeb3c248e9371dd789fb66c99df9a7af12e2e7'}
LEAD_SOURCE={'mon-art-003-b07-r4':'f7585fcac521d74ecd4963806fe8e755abde7e427f38e160e87b5152912b0fa5'}
ART_E_SOURCE={'mon-art-003-b07-r5':'771909155c2f011737f06cf013d681a0c00349e801920a6bfa27a3c906b3a650'}
MASTER_SOURCE={'mon-art-003-b03-r1':'1cbf95e4ad16db911007b5833d93db8d5edaf6b536b5ce058d5fabef3aadfd2f'}
MASTER_DIAGNOSTICS={
 'creative-director':('003edcbc850f95a1d62d4388e9edc034c69e4d70c45eca11403247bdb62ddb92',[180,224],[90,220],[650,505],210,1.4),
 'lead-developer':('f1da7bd0b031520dfe31daea09ef8f5f4a9acb54aa2c56fbfd6a329fb6e417c8',[180,224],[90,220],[1410,520],210,1.4),
 'kapi':('a4a9768bc853920b7fde95efd5d1465119698da55a017e93296414381206b4ae',[128,160],[64,156],[1110,535],100,100/95),
}
RAIN_HASH='cffcdc4dfddad93a6f1b8fedcda29fdc45d9bcf6201a484201f7104c52159b6f'
PROPORTION_SCALE={"creative-director":1.4,"lead-developer":1.4,"kapi":1.05}
PLACEMENTS={'creative-director':([650,505],'director','Creative Director'),'lead-developer':([1410,500],'lead','Lead Developer'),'kapi':([1110,535],None,'Kapi')}

def compose(registry,out,scale=1.0,sources=None,include_grounding=True,include_approval=False,include_lead=False,proportions_review=False,include_art_e=False,master_scale_diagnostic=False):
    require(type(scale) in (int,float) and .7<=scale<=1.3,'Internal review scale must be 0.7..1.3')
    require(not proportions_review or (scale==1.0 and include_grounding),'Proportions review requires grounded source at reference scale')
    require(not master_scale_diagnostic or (include_art_e and proportions_review and include_grounding),'Master-scale diagnostic requires exact ART-E and grounded proportions review')
    sources=dict(sources or SOURCES)
    if not include_grounding:sources={k:v for k,v in sources.items() if not k.startswith('mon-art-003-b07-')}
    approval=None
    if include_approval:
        aid,ash=next(iter(APPROVAL_SOURCE.items()));arow,apack=registry.verify(aid,ash);require(arow['project']==PROJECT and arow['assignment']=='MON-ART-003' and arow['stage']=='interactions' and apack is None,'Source-only ART-B batch required');approval=(registry.root(aid),arow)
    lead=None
    if include_lead:
        require(approval is not None,'ART-D requires verified ART-B context')
        lid,lsha=next(iter(LEAD_SOURCE.items()));lrow,lpack=registry.verify(lid,lsha);require(lrow['project']==PROJECT and lrow['assignment']=='MON-ART-003' and lrow['stage']=='interactions' and lpack is None,'Source-only ART-D batch required');lead=(registry.root(lid),lrow)
    verified={}
    for ident,sha in sources.items():
        row,pack=registry.verify(ident,sha)
        require(row['project']==PROJECT and row['assignment']=='MON-ART-003','Wrong source identity')
        require(row['stage'] not in verified,'Duplicate source stage')
        verified[row['stage']]=(registry.root(ident),row,pack)
    require(set(verified) in ({'occlusion','miniatures','portraits'},{'occlusion','miniatures','portraits','interactions'}),'Exactly B02/B04/B06 with optional fixed B07 grounding required')
    grounding=verified.get('interactions')
    if grounding:require(scale==1.0,'Fixed B07 shadows require the delivered 100% actor scale; omit grounding for scale comparisons')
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
    ambient=None;diagnostics={};art_e_root=None
    if include_art_e:
        require(grounding is not None,'ART-E source grounding context required')
        eid,esh=next(iter(ART_E_SOURCE.items()));row,ep=registry.verify(eid,esh)
        require(row['project']==PROJECT and row['assignment']=='MON-ART-003' and row['stage']=='interactions' and ep is None,'Exact source-only ART-E required')
        art_e_root=registry.root(eid);mid,msha=next(iter(MASTER_SOURCE.items()));mr,mp=registry.verify(mid,msha)
        require(mr['project']==PROJECT and mr['assignment']=='MON-ART-003' and mr['stage']=='character-masters' and mp is None,'Exact original B03 master source required')
        master_root=registry.root(mid);groot,grow,_=grounding
        original={'mon-art-003-b02-r2.zip':erow,'mon-art-003-b03-r1.zip':mr,'mon-art-003-b04-r1.zip':mrow,'mon-art-003-b07-r1.zip':grow}
        require(json.loads((art_e_root/'source/source-archives.json').read_text())=={k:{'sha256':v['archive_sha256'],'bytes':v['archive_bytes']} for k,v in original.items()},'ART-E source archive identity mismatch')
        refs={'source/hq-original-full-resolution.png':env/'source/hq-original-full-resolution.png','source/environment-reference.json':env/'scene.json'}
        for a in minis['assets']:refs['source/'+a['id']+'-b04.png']=mini/a['path']
        for a in json.loads((groot/'grounding.json').read_text())['assets']:refs['source/'+a['actor']+'-contact.png']=groot/a['path']
        for ident in PLACEMENTS:refs['source/'+ident+'-b03.png']=master_root/'masters'/ (ident+'.png')
        require(all((art_e_root/k).read_bytes()==v.read_bytes() for k,v in refs.items()),'ART-E source reference mismatch')
        ambient=json.loads((art_e_root/'ambience.json').read_text());frames=[{'rect':[(i%10)*200,(i//10)*163,200,163],'ms':100} for i in range(60)]
        layer={'id':'hq-window-rain-art-e','purpose':'window-weather','asset':'hq-window-rain-atlas','rect':[862,0,200,163],'z':1,'frames':frames}
        require(ambient['scene_size']==m['size']==[1672,941] and ambient['source_hq_sha256']==digest(refs['source/hq-original-full-resolution.png'].read_bytes()) and ambient['ambient_layers']==[layer] and ambient['loop_duration_ms']==6000,'ART-E native ambient placement or timing mismatch')
        require(ambient['asset']=={'id':'hq-window-rain-atlas','path':'exports/window-rain-atlas.png','size':[2000,978],'sha256':RAIN_HASH,'filter':'linear'},'ART-E atlas identity mismatch')
        if master_scale_diagnostic:
            da=json.loads((art_e_root/'miniatures-diagnostic.json').read_text());require(da['status']=='diagnostic; independent character reauthoring not met' and da['scene_size']==m['size'] and len(da['actors'])==3,'ART-E diagnostic context mismatch')
            for a in da['actors']:
                ident=a['id'];sha,size,anchor,pos,height,shadow_scale=MASTER_DIAGNOSTICS[ident]
                require(ident not in diagnostics and a.get('role')==PLACEMENTS[ident][1] and a['sha256']==sha and a['path']=='diagnostics/'+ident+'-native-scale.png' and a['size']==size and a['anchor']==anchor and a['position']==pos and a['visible_height']==height and a['scale']==1 and a['filter']=='linear' and a['status']=='source-derived comparison only; no independent redraw' and a['source_sha256']==digest(refs['source/'+ident+'-b03.png'].read_bytes()),'ART-E diagnostic identity mismatch')
                sh=a['shadow_proposal'];require(sh=={'source':'source/'+ident+'-contact.png','sha256':digest(refs['source/'+ident+'-contact.png'].read_bytes()),'anchor':[64,20],'scale':shadow_scale,'offset':[0,0],'z':pos[1]-1,'position':pos},'ART-E diagnostic shadow mismatch');diagnostics[ident]=a
            require(set(diagnostics)==set(PLACEMENTS),'Exact three diagnostic identities required')
        sources.update(ART_E_SOURCE);sources.update(MASTER_SOURCE)
    out=Path(out);require(not out.exists(),'Immutable review output exists; use new folder')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.static-review-') as tmp:
        root=Path(tmp)/'scene';root.mkdir();assets=[]
        def copy_asset(a,src,ident):
            data=(src/a['path']).read_bytes()
            require(digest(data)==a['sha256'] and png_size(data)==a['size'],'Source texture mismatch '+ident)
            name='textures/'+ident+'.png';p=root/name;p.parent.mkdir(exist_ok=True);p.write_bytes(data)
            assets.append(dict(id=ident,path=name,size=a['size'],sha256=a['sha256'],filter=a['filter'],license=a.get('license','Personal noncommercial review/integration only; see verified source batch rights'),provenance=a.get('provenance','Exact PNG bytes from verified source archive')))
        for a in m['assets']:copy_asset(a,env,a['id'])
        actors=[]
        for a in minis['assets']:
            ident=a['id'];pos,role,name=PLACEMENTS[ident];require(a.get('role')==role,'Role mismatch '+ident)
            aid=ident+'-static';a=diagnostics.get(ident,a);copy_asset(a,art_e_root if ident in diagnostics else mini,aid);expressions={}
            for expr,pa in by_actor[ident].items():
                pid=ident+'-'+expr;copy_asset(pa,portraits,pid);expressions[expr]=pid
            actor=dict(id=ident,name=name,position=pos,scale=a['scale']*scale,anchor=a['anchor'],z=0,depth='feet',clips={'idle':{'asset':aid,'frames':[{'rect':[0,0,*a['size']],'ms':1000}],'loop':False}},portraits=expressions)
            if proportions_review:
                actor['scale']*=PROPORTION_SCALE[ident]
                if ident=='lead-developer':actor['position']=[1410,520]
            if ident in diagnostics:actor.update(position=a['position'],scale=1,anchor=a['anchor'])
            if role:actor['role']=role
            actors.append(actor)
        if grounding:
            shadow_root,shadow_row,shadow_pack=grounding
            require(shadow_pack is None,'Fixed grounding batch must be source-only')
            g=json.loads((shadow_root/'grounding.json').read_text(encoding='utf-8'))
            require(g.get('source_archive_hashes')=={'B02-r2':erow['archive_sha256'],'B04-r1':mrow['archive_sha256']},'Grounding source revision mismatch')
            require(len(g['assets'])==3 and {a['actor'] for a in g['assets']}==set(PLACEMENTS),'Expected one fixed shadow per actor')
            for a in g['assets']:
                actor=next(x for x in actors if x['id']==a['actor']);pos=PLACEMENTS[actor['id']][0];ident=actor['id']+'-contact'
                require(a['scale']==1 and (proportions_review or actor['scale']==1) and a['position']==pos and a['anchor']==[64,20] and a['size']==[128,40] and a['rect']==[pos[0]-64,pos[1]-20,128,40] and a['z']==pos[1]-1,'Fixed shadow placement/depth mismatch')
                # Never execute artist source; only copy exact verified texture bytes.
                copy_asset(a,shadow_root,ident)
                if proportions_review:
                    actor['contact_shadow']=dict(asset=ident,anchor=a['anchor'])
                    if actor['id'] in diagnostics:actor['contact_shadow']['scale']=diagnostics[actor['id']]['shadow_proposal']['scale']
                else:m['layers'].append(dict(asset=ident,rect=a['rect'],z=a['z']))
        m.update(id='hq-slice-003-static-review-r3-'+('grounded-' if grounding else 'unshadowed-')+str(round(scale*100)),assets=assets,actors=actors,hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]},review_mode='static-internal')
        if approval:
            src,arow=approval;props=json.loads((src/'props.json').read_text(encoding='utf-8'))
            require(m['size']==[1672,941] and erow['scene']['id']=='hq-slice-003-b02-r2' and props['scene_reference']=={'id':'hq-slice-003-b02-r2','size':[1672,941],'source_sha256':digest((env/'source/hq-original-full-resolution.png').read_bytes())},'Approval prop source scene mismatch')
            placement=props['placement'];require(placement['rect']==[310,306,90,76] and placement['z']==497 and placement['anchor']==[0,0] and placement['opacity']==1 and props['hotspot']=={'role':'director','rect':[316,314,82,66]},'Approval prop placement mismatch')
            v=props['state_variants'];require(v=={'normal':'approval-desk-normal','pending-review':'approval-desk-pending'},'Approval prop variants mismatch')
            for ident in v.values():copy_asset(next(a for a in props['assets'] if a['id']==ident),src,ident)
            m['approval_prop']={'rect':placement['rect'],'z':placement['z'],**v,'hotspot':props['hotspot']};m['id']+='-approval';sources.update(APPROVAL_SOURCE)
        if lead:
            src,lrow=lead;props=json.loads((src/'props.json').read_text(encoding='utf-8'))
            require(props['assignment']=='MON-ART-003' and props['package']=='ART-D' and props['scene_reference']=={'id':'hq-slice-003-b02-r2','size':[1672,941],'source_sha256':digest((env/'source/hq-original-full-resolution.png').read_bytes())},'Lead prop source scene mismatch')
            refs={'source/hq-original-full-resolution.png':env/'source/hq-original-full-resolution.png','source/environment-reference.json':env/'scene.json','source/miniatures-reference.json':mini/'miniatures.json','source/approval-desk-reference.json':approval[0]/'props.json','source/approval-desk-reference.png':approval[0]/'exports/approval-desk-normal.png','source/paper-texture.png':approval[0]/'source/paper-texture.png'}
            require(props['source_sha256']=={k:digest(v.read_bytes()) for k,v in refs.items()} and all((src/k).read_bytes()==v.read_bytes() for k,v in refs.items()),'Lead prop source reference mismatch')
            place=props['placement'];require(place['rect']==[1134,235,40,42] and place['anchor']==[0,0] and place['z']==275 and place['opacity']==1 and props['hotspot']=={'role':'lead','rect':[1140,237,30,37]} and props['actor_reference']=='lead-developer','Lead prop placement mismatch')
            v=props['state_variants'];require(v=={'neutral':'engineering-delivery-neutral','delivery-awaiting-lead-review':'engineering-delivery-awaiting-lead-review'},'Lead prop variants mismatch')
            for ident in v.values():copy_asset(next(a for a in props['assets'] if a['id']==ident),src,ident)
            m['lead_prop']={'rect':place['rect'],'z':place['z'],'normal':v['neutral'],'delivery-awaiting-lead-review':v['delivery-awaiting-lead-review'],'hotspot':props['hotspot']};m['id']+='-lead';sources.update(LEAD_SOURCE)
        if proportions_review:m['id']+='-proportions'
        if ambient:
            copy_asset(ambient['asset'],art_e_root,ambient['asset']['id']);m['ambient_layers']=ambient['ambient_layers'];m['id']='hq-slice-003-r5-static-'+str(round(scale*100))+('-grounded' if grounding else '')+('-approval' if approval else '')+('-lead' if lead else '')+('-proportions' if proportions_review else '')+'-rain'
        if master_scale_diagnostic:m['id']=m['id'].replace('-proportions','')+'-masters';m['character_review']='master-scale-diagnostic'
        (root/'scene.json').write_text(json.dumps(m,indent=2),encoding='utf-8',newline='\n')
        pack=ScenePack(root);check_runtime_pack(pack)
        evidence={'project':PROJECT,'assignment':'MON-ART-003','source_archives':sources,'scene_sha256':digest((root/'scene.json').read_bytes()),'texture_hashes':{k:digest(v) for k,v in pack.files.items()},'scale_multiplier':scale,'proportions_review':proportions_review,'ambient_review':bool(ambient),'master_scale_diagnostic':master_scale_diagnostic,'character_source':'original B03 master-derived static diagnostic; no independent redraw' if master_scale_diagnostic else 'B04 static miniatures','actor_scales':{a['id']:a['scale'] for a in actors},'actor_positions':{a['id']:a['position'] for a in actors},'creative_status':'review-only','motion':'stationary actors; independent authored rain only' if ambient else 'none; one-frame static display','placements':'provisional engineering positions; no navigation; optional explicit approval prop hotspot','approval_prop':'recorded state binding; inspection only' if approval else 'none','lead_prop':'verified receipt binding; inspection only' if lead else 'none','grounding':('actor-owned scaled contact masks; diagnostic only' if proportions_review else 'fixed 100% B07-r1 contact masks') if grounding else 'none','source_ledger':'PR #6 4526a0a82ef54d21488136ede8e8611f262b4b29'}
        (root/'review-evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8',newline='\n');root.rename(out)
    return evidence

def main():
    p=argparse.ArgumentParser();p.add_argument('--store',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--scale',type=float,default=1.0);p.add_argument('--no-grounding',action='store_true');p.add_argument('--approval-prop',action='store_true');p.add_argument('--lead-prop',action='store_true');p.add_argument('--proportions-review',action='store_true');p.add_argument('--art-e-ambient',action='store_true');p.add_argument('--master-scale-diagnostic',action='store_true');a=p.parse_args()
    print(json.dumps(compose(Registry(a.store),a.out,a.scale,include_grounding=not a.no_grounding,include_approval=a.approval_prop,include_lead=a.lead_prop,proportions_review=a.proportions_review,include_art_e=a.art_e_ambient,master_scale_diagnostic=a.master_scale_diagnostic),indent=2))
if __name__=='__main__':main()
