"""Exact-source chair occlusion support for Stickman office-1, not a seated pose.
The original painted chair remains in the clean composite: this fixed foreground
layer only restores its visible pixels over a future actor. Hidden surfaces are
not recovered. Editable polygons are traced from the native source, not a
physical seat anchor or proof of a fitting character.
"""
import hashlib,json
from pathlib import Path
BASE='bf68878761056add0757c3c1a04659d7a296c80452625378ff2983af6ba71836'
SCENE='50026a2c9ee353a057056cee571c01e891e16281eb4ff26b91a346d4cbf86ccf'
FLOOR='038f98a7568336c9e9c58160497c23d1ccd8f4b97ac5bf05453dc04a8028deb3'
RECT=[1058,394,183,185]
POLYGONS=[
 [[1072,420],[1071,413],[1074,406],[1080,400],[1089,397],[1104,397],[1119,401],[1128,405],[1132,411],[1131,421],[1126,429],[1107,428],[1081,424]],
 [[1061,430],[1068,425],[1075,423],[1090,426],[1114,429],[1132,431],[1141,437],[1145,450],[1149,465],[1160,486],[1165,500],[1165,512],[1160,525],[1152,537],[1144,543],[1130,547],[1111,546],[1098,543],[1085,537],[1076,529],[1073,520],[1075,509],[1078,495],[1076,481],[1071,463],[1065,446]],
 [[1078,541],[1084,537],[1090,533],[1090,516],[1094,507],[1104,507],[1114,510],[1114,522],[1111,538],[1110,550],[1114,566],[1112,574],[1105,577],[1094,571],[1090,560],[1087,550],[1080,550]],
 [[1172,513],[1175,508],[1196,504],[1219,501],[1228,502],[1232,506],[1231,512],[1220,516],[1206,518],[1202,533],[1199,550],[1195,567],[1190,573],[1183,572],[1180,567],[1185,547],[1189,532],[1191,521],[1184,520],[1175,520]],
]
# Overview chair, much smaller and different geometry. Retain as separate
# preparation evidence, never claim the close-up is a physically matched view.
OVER_RECT=[260,113,51,44]
OVER_POLYGONS=[[[274,121],[277,118],[287,116],[297,116],[301,121],[302,131],[300,142],[298,146],[274,146],[271,143],[272,135]],[[262,136],[265,136],[271,140],[272,146],[270,150],[266,147],[264,141]],[[299,133],[304,132],[307,136],[307,145],[303,148],[301,145]]]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def extract(source,rect,polygons,output):
    from PIL import Image,ImageDraw,ImageChops
    im=Image.open(source).convert('RGBA');x,y,w,h=rect;crop=im.crop((x,y,x+w,y+h));scale=4
    hi=Image.new('L',(w*scale,h*scale));d=ImageDraw.Draw(hi)
    for poly in polygons:d.polygon([((a-x)*scale,(b-y)*scale) for a,b in poly],fill=255)
    mask=hi.resize((w,h),Image.Resampling.BOX);overlay=crop.copy();overlay.putalpha(mask);overlay.save(output)
    replay=im.copy();replay.alpha_composite(overlay,(x,y))
    if ImageChops.difference(im.convert('RGB'),replay.convert('RGB')).getbbox() or replay.getchannel('A').getextrema()!=(255,255):raise ValueError('exact source reconstruction failed')
    return dict(rect=rect,polygons=polygons,sha256=sha(output.read_bytes()),mask_nonzero=sum(v>0 for v in mask.getdata()),mask_opaque=sum(v==255 for v in mask.getdata()),reconstruction_exact=True)
def prepare(root):
    root=Path(root);catalog=root/'catalog';room=catalog/'office-1';source=room/'base.png';scene=room/'scene.json';floor=catalog/'cutaway-floor-1/base.png';art=root/'art-source'
    for p,h in ((source,BASE),(scene,SCENE),(floor,FLOOR)):
        if sha(p.read_bytes())!=h:raise ValueError('Wrong exact interaction source '+str(p))
    out=room/'chair-foreground.png';out2=art/'overview-chair-foreground.png'
    if out.exists() or out2.exists():raise ValueError('No overwrite of prepared artwork')
    detail=extract(source,RECT,POLYGONS,out);overview=extract(floor,OVER_RECT,OVER_POLYGONS,out2)
    m=json.loads(scene.read_bytes());m['assets'].append(dict(id='chair-foreground',path=out.name,size=RECT[2:],sha256=detail['sha256'],filter='linear',license='Private Monolith project review; no redistribution',provenance='Native exact RGB from pinned office base; manually traced editable occlusion polygons; no concealed surface recovery or actual pose'));m['layers'].append(dict(asset='chair-foreground',rect=RECT,z=450));dump(scene,m)
    index=catalog/'rooms.json';c=json.loads(index.read_bytes());c['rooms']['office-1']['scene_sha256']=sha(scene.read_bytes());dump(index,c)
    evidence=dict(version='1.0',project=c['project'],role='lead',room='office-1',detail_source_sha256=BASE,original_scene_sha256=SCENE,overview_source_sha256=FLOOR,detail=detail,overview=overview,scene_sha256=sha(scene.read_bytes()),standing_or_seated_character=False,seat_anchor_verified=False,physical_equivalence_verified=False,limitations='Traced foreground pixels only. Base still includes original chair; no hidden-surface recovery, actual pose fit, or movement. Overview and detail chair shapes and perspective differ.')
    dump(art/'room-interaction-evidence.json',evidence);return evidence
