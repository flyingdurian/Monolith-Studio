"""Deterministic static seated placement from the exact Art Director CHARACTER-01 PNG.
No change to original base or cutaways. No fabricated standing/overview artwork.
Pillow and NumPy are authoring-time dependencies only.
"""
import argparse,hashlib,json,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
ORIGINAL='734bc860b4a0b334156f91549e72a9d5ed4858cb1a5ec85f159443db078a1527'
BASE='bf68878761056add0757c3c1a04659d7a296c80452625378ff2983af6ba71836'
CHAIR='33398becf58ea87c43ad30a03908989e5a4002c4e6d1d0115487d8c8af89c869'
SCENE='09879a093b914fcd7b776c1708b661f30ca1066b1079d4056e1062b4371e816d'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write_json(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def prepare(root,source):
    root=Path(root);source=Path(source);room=root/'catalog/office-1';scene=room/'scene.json';catalog=root/'catalog/rooms.json'
    assert sha(source)==ORIGINAL and sha(room/'base.png')==BASE and sha(room/'chair-foreground.png')==CHAIR and sha(scene)==SCENE
    original=Image.open(source);original.verify();original=Image.open(source).convert('RGBA');a=np.array(original)
    assert original.size==(1122,1402) and hashlib.sha256(a.tobytes()).hexdigest()=='abcc3d35c5fa597bea1045126c3a0d434dc02c37ff9b1b1648abcbf199fd0dcc'
    cleaned=a.copy();cleaned[cleaned[:,:,3]<16]=0;img=Image.fromarray(cleaned).resize((269,336),Image.Resampling.LANCZOS);img.save(room/'character01-seated.png')
    # A small, deliberately provisional contact-shadow layer, separate from source art.
    # Keep the original chair and desk untouched. Soft elliptical shadows beneath boot soles.
    shadow=Image.new('RGBA',(128,37));mask=Image.new('L',shadow.size);draw=ImageDraw.Draw(mask);draw.ellipse((5,7,65,20),fill=60);draw.ellipse((65,22,120,31),fill=65);mask=mask.filter(ImageFilter.GaussianBlur(3));shadow.putalpha(mask);shadow.save(room/'character01-contact.png')
    m=json.loads(scene.read_bytes());c=json.loads(catalog.read_bytes())
    for name,size,desc in [('character01-seated',[269,336],'CHARACTER-01 exact original '+ORIGINAL+'; alpha below 16 removed; uniform LANCZOS native derivative'),('character01-contact',[128,37],'Lead-authored provisional localized foot-contact shadow; no calibrated lighting claim')]:
        f=room/(name+'.png');m['assets'].append(dict(id=name,path=f.name,size=size,sha256=sha(f),filter='linear',license='Private Monolith Studio project review; no redistribution',provenance=desc))
    pose=dict(actor='stickman-lead-character01',label='CHARACTER-01 seated preview',region=[1038,320,269,340],asset='character01-seated',position=[1140,543],anchor=[102,223],z=400,remove_layers=[],layers=[dict(asset='character01-contact',rect=[1159,623,128,37],z=350)],empty_default=True)
    m['actors']=[dict(id=pose['actor'],role='lead',name='Stickman Lead Developer — provisional art',position=pose['position'],anchor=pose['anchor'],scale=1,z=400,depth='fixed',clips={'idle':dict(asset=pose['asset'],loop=False,frames=[dict(rect=[0,0,269,336],ms=1000)])})];m['review_pose']=pose
    write_json(scene,m);c['rooms']['office-1']['scene_sha256']=sha(scene);write_json(catalog,c)
    # Independent native composition with exact identity patches; dynamic heading not baked.
    base=Image.open(room/'base.png').convert('RGBA');chair=Image.open(room/'chair-foreground.png').convert('RGBA')
    empty=base.copy();empty.alpha_composite(chair,(1058,394));assert np.array_equal(np.array(empty),np.array(base))
    occupied=base.copy();occupied.alpha_composite(shadow,(1159,623));occupied.alpha_composite(img,(1038,320));occupied.alpha_composite(chair,(1058,394))
    for s in c['rooms']['office-1']['identity']:
        if s['patch']:
            tex=Image.open(room/(s['patch']+'.png')).convert('RGBA');empty.alpha_composite(tex,tuple(s['rect'][:2]));occupied.alpha_composite(tex,tuple(s['rect'][:2]))
    diff=np.any(np.array(empty)!=np.array(occupied),axis=2);yy,xx=np.where(diff);assert (xx.min()>=1038 and xx.max()<1307 and yy.min()>=320 and yy.max()<660)
    art=root/'art-source';shutil.copyfile(source,art/'CHARACTER-01-original.png');occupied.save(art/'CHARACTER-01-occupied-native.png');empty.save(art/'CHARACTER-01-empty-native.png')
    evidence=dict(kind='character01-detail-review',source_sha256=ORIGINAL,base_sha256=BASE,chair_sha256=CHAIR,pose_sha256=sha(room/'character01-seated.png'),shadow_sha256=sha(room/'character01-contact.png'),scene_sha256=sha(scene),source_size=[1122,1402],derived_size=[269,336],alpha_threshold=16,removed_nonzero_alpha=int(((a[:,:,3]>0)&(a[:,:,3]<16)).sum()),changed_pixels=int(diff.sum()),changed_bounds=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],empty_default=True,standing_asset=False,overview_pose=False,creative_acceptance=False,activity_telemetry=False,limitations=['Gaze turned toward viewer; not typing animation.','Near hand is slightly in front of keyboard; exact hand and pelvis contact not established.','Provisional ground shadows; physical fit not calibrated.','Cutaway chair has a different perspective; matching overview pose still needs independently authored art.','Visual identity resembles original Monolith Lead; separate role/project binding is not proof of distinct visual identity.'])
    write_json(art/'CHARACTER-01-evidence.json',evidence);return evidence
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(prepare(a.root,a.source),indent=2))
