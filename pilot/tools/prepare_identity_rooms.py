"""Developer-only preparation of the three Director-reviewed painterly plates.
Original full images remain immutable. Sign surface crops are independent editable
native patches, restored exactly for current project labels; a clean plate is
locally restored for replacement labels. No claimed concealed furniture recovery,
character clearance, live activity, or room-cutaway authorship. Runtime is stdlib.
Requires existing Pillow, numpy, OpenCV for offline source preparation only.
"""
import argparse,hashlib,json,sys
from pathlib import Path
from PIL import Image
import numpy as np
import cv2
source_root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(source_root/"pilot" if (source_root/"pilot").is_dir() else source_root))
from studio_directory import RoomCatalog,planned
from studio_identity import identity_value,resolve_signs
from studio_layout import overlaps

PROJECT='flyingdurian/stickman-vancouver'
SOURCES={
 'floor-1-hub':('stickman_vancouver_studio_hub.png','de8f98ddcca86e16bd287f56a404933adfbc487aac934a0b3869bdbbbd1fd2e5'),
 'floor-2-hub':('rainy_night_collaboration_hub.png','89e2921f49515f40de8521106f013e370671297b8212810737951076126aee29'),
 'office-1':('stickman_vancouver_lead_developer_office.png','5bd7763dea37d70da57b0d37e5bf46800fcc54fee880808693f447c1f8aaf1fc')}
# Every region is native, manually surveyed against the supplied 1672×941 art.
# [x,y,w,h], binding, target, style. Exact patches are replaceable independently.
REGIONS={
 'floor-1-hub':[
  ([675,112,324,29],'project-name',None,'gold'),([755,66,139,45],'project-mark',None,'gold'),([707,144,193,20],'floor-title','floor-1','gold'),([921,144,28,20],'floor-number','floor-1','gold'),
  ([343,91,91,22],'floor-to','floor-2','gold'),([332,114,113,19],'floor-wing','floor-2','gold'),
  ([1243,110,125,31],'office-role','office-1','gold'),([65,137,43,34],'office-number','office-2','gold'),([179,158,36,31],'office-number','office-3','gold'),([1477,156,35,33],'office-number','office-4','gold'),([1578,139,38,34],'office-number','office-5','gold'),
  ([1272,217,73,30],'project-mark',None,'glass'),([1274,251,72,18],'office-title','office-1','glass'),([1285,270,54,17],'role-title','office-1','glass'),
  ([54,245,50,35],'project-mark',None,'glass'),([58,283,44,42],'office-title','office-2','glass'),([169,248,47,30],'project-mark',None,'glass'),([174,280,37,34],'office-title','office-3','glass'),
  ([1476,245,46,35],'project-mark',None,'glass'),([1478,281,43,34],'office-title','office-4','glass'),([1578,246,52,34],'project-mark',None,'glass'),([1579,283,48,41],'office-title','office-5','glass'),
  ([425,532,216,26],'room-title','floor-1-hub','gold'),([572,407,59,34],'project-mark',None,'screen')],
 'floor-2-hub':[
  ([671,103,332,30],'project-name',None,'gold'),([763,55,145,45],'project-mark',None,'gold'),([641,137,400,24],'floor-heading','floor-2','gold'),
  ([364,98,65,19],'floor-to','floor-1','gold'),([331,117,133,17],'room-title','floor-1-hub','gold'),
  ([1199,93,151,25],'floor-heading','floor-2','gold'),([1236,133,119,21],'room-title','floor-2-hub','gold'),([1237,160,118,17],'room-title','floor-2-break-area','gold'),([1237,184,116,18],'room-title','meeting-room','gold'),([1236,208,116,20],'office-range','floor-2','gold'),
  ([65,150,41,35],'office-number','office-6','gold'),([182,168,36,36],'office-number','office-7','gold'),([1424,179,30,27],'office-number','office-8','gold'),([1500,162,33,35],'office-number','office-9','gold'),([1592,147,38,35],'office-number','office-10','gold'),
  ([53,258,52,34],'project-mark',None,'glass'),([56,296,48,36],'office-title','office-6','glass'),([176,259,40,34],'project-mark',None,'glass'),([176,294,43,33],'office-title','office-7','glass'),([1432,259,31,29],'project-mark',None,'glass'),([1431,290,33,31],'office-title','office-8','glass'),([1509,259,35,29],'project-mark',None,'glass'),([1508,291,37,34],'office-title','office-9','glass'),([1600,257,39,31],'project-mark',None,'glass'),([1599,293,42,38],'office-title','office-10','glass')],
 'office-1':[
  ([96,66,72,22],'floor-to','floor-1','gold'),([78,88,120,30],'room-title','floor-1-hub','gold'),
  ([365,122,75,40],'project-mark',None,'gold'),([317,162,173,24],'project-name',None,'gold'),([342,187,117,16],'floor-title','floor-1','gold'),([352,240,104,27],'office-title','office-1','gold'),([322,267,164,26],'role-title','office-1','gold'),
  ([95,219,62,34],'project-mark',None,'glass'),([81,257,87,37],'project-name',None,'glass'),
  ([1525,195,96,23],'work-heading','office-1','paper'),
  ([1325,442,19,17],'project-mark',None,'paper'),([619,590,16,17],'project-mark',None,'paper'),([1331,128,24,18],'project-mark',None,'gold'),([1428,119,24,18],'project-mark',None,'gold')]
}
# The generated checklist falsely depicted completed work. Remove the full printed
# checklist area; no exact patch is exposed to the runtime. Whiteboard remains.
ERASE={'office-1':[[1524,218,99,109]]}
PORTALS={
 'floor-1-hub':[{'to':'floor-2-hub','rect':[316,153,153,217]},{'to':'office-1','rect':[1235,173,144,299]}],
 'floor-2-hub':[{'to':'floor-1-hub','rect':[321,162,144,287]}],
 'office-1':[{'to':'floor-1-hub','rect':[33,141,164,363]}]}
DESK=[917,306,648,355]

def ink_mask(rgb,style,kind=None):
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    r,g,b=(rgb[:,:,i].astype(np.int16) for i in range(3))
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))
    if style=='paper':
        local=cv2.morphologyEx(gray,cv2.MORPH_BLACKHAT,kernel)
        ink=(local>15)&(gray<155)
    else:
        local=cv2.morphologyEx(gray,cv2.MORPH_TOPHAT,kernel)
        # Bright warm lettering is narrow relative to the wooden/glass surfaces.
        # Include antialiasing fringes without erasing surrounding carved borders.
        ink=(r>145)&(g>110)&(r>=b+15)&(local>10)
        ink|=(r>205)&(g>160)&(gray>155)&(local>4)
        if kind=='project-mark':ink|=(r>182)&(g>140)&(r>b+15)&(gray>155)
    return cv2.dilate(ink.astype(np.uint8)*255,np.ones((3,3),np.uint8),iterations=2)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write_json(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def build(sources,out,project):
    assert project['repo']==PROJECT
    out=Path(out);out.mkdir(parents=True,exist_ok=False);plan=planned(project);catalog=dict(version='1.0',project=PROJECT,capacity=plan['agent_capacity'],preferred_view='master',slot_roles=[x['role'] for x in plan['agent_slots']],rooms={});report={}
    for room,(name,digest) in SOURCES.items():
        original=Path(sources)/name;assert sha(original)==digest,name
        image=Image.open(original).convert('RGB');w,h=image.size;assert (w,h)==(1672,941)
        src=np.asarray(image).copy();mask=np.zeros((h,w),np.uint8);rects=[];folder=out/room;folder.mkdir();assets=[];signs=[]
        def asset(ident,im):
            path=folder/(ident+'.png');im.save(path,compress_level=9);assets.append(dict(id=ident,path=path.name,size=list(im.size),sha256=sha(path),filter='linear',license='Private Monolith project review; no redistribution',provenance='Exact developer-prepared derivative of '+name+' SHA-256 '+digest))
            return ident
        for i,(r,k,t,style) in enumerate(REGIONS[room]):
            x,y,rw,rh=r;assert not any(overlaps(r,q) for q in rects),(room,r,rects);assert x>=0 and y>=0 and x+rw<=w and y+rh<=h;rects.append(r);mask[y:y+rh,x:x+rw]=ink_mask(src[y:y+rh,x:x+rw],style,k)
            ident='sign-'+str(i+1).zfill(2);sign=dict(id=ident,kind=k,target=t,rect=r,style=style,baseline='',patch=None)
            if k!='work-heading':sign['baseline']=identity_value(sign,project,plan);sign['patch']=asset(ident,image.crop((x,y,x+rw,y+rh)).convert('RGBA'))
            signs.append(sign)
        for r in ERASE.get(room,[]):
            x,y,rw,rh=r;assert not any(overlaps(r,q) for q in rects);rects.append(r);mask[y:y+rh,x:x+rw]=ink_mask(src[y:y+rh,x:x+rw],'paper')
        # Restore only declared identity surfaces, using adjacent original artwork.
        # Unmasked pixels remain exact. Large sign panels retain their original
        # carved frames/lighting; clean interiors are source-derived, not original hidden pixels.
        clean=cv2.inpaint(src,mask,4,cv2.INPAINT_TELEA);clean[mask==0]=src[mask==0]
        asset('base',Image.fromarray(clean).convert('RGBA'))
        m=dict(version='1.1',id='painterly-'+room,project=PROJECT,size=[w,h],assets=assets,layers=[dict(asset='base',rect=[0,0,w,h],z=0)],actors=[],hotspots=[],walkable=[],navigation={'nodes':[],'edges':[]},review_mode='static-internal')
        if room=='office-1':m['review_workstations']=[dict(role='lead',rect=DESK)]
        write_json(folder/'scene.json',m);catalog['rooms'][room]=dict(directory=room,scene_sha256=sha(folder/'scene.json'),portals=PORTALS[room],identity=signs)
        exact=Image.fromarray(clean).convert('RGBA')
        for sign in signs:
            if sign['patch']:exact.alpha_composite(Image.open(folder/(sign['patch']+'.png')).convert('RGBA'),tuple(sign['rect'][:2]))
        result=np.asarray(exact)[:,:,:3];changed=np.any(result!=src,axis=2);deliberate=np.zeros((h,w),bool)
        for sign in signs:
            if sign['patch'] is None:
                x,y,rw,rh=sign['rect'];deliberate[y:y+rh,x:x+rw]=True
        for x,y,rw,rh in ERASE.get(room,[]):deliberate[y:y+rh,x:x+rw]=True
        assert not np.any(changed&~deliberate),(room,'unintended change')
        exact.save(folder/'assembled-exact-before-dynamic-text.png',compress_level=9)
        report[room]=dict(source_sha256=digest,size=[w,h],sign_surfaces=len(signs),exact_reconstruction_outside_deliberate_work_board=True,changed_pixels=int(changed.sum()),allowed_work_board_pixels=int(deliberate.sum()),clean_changed_pixels=int(np.any(clean!=src,axis=2).sum()),outside_identity_rects_changed=int(np.any((clean!=src)&(mask[:,:,None]==0),axis=2).sum()))
    write_json(out/'rooms.json',catalog);RoomCatalog(out/'rooms.json').program(project);write_json(out/'verification.json',report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--output',required=True);p.add_argument('--project',required=True);a=p.parse_args();print(json.dumps(build(a.sources,a.output,json.loads(Path(a.project).read_text())),indent=2))
