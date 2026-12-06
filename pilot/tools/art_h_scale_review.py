"""Independent ART-H scale diagnostic, not production artwork or navigation."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def sha(b):return hashlib.sha256(b).hexdigest()
def read_zip(path,expected):
 raw=path.read_bytes();assert sha(raw)==expected;z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None;return z

def build(concept_zip,masters_zip,out):
 out.mkdir(parents=True,exist_ok=False)
 z=read_zip(concept_zip,'af19df28619aa34cff667ab541deacb3690df7b15d616673c903b7ca0056940e');m=json.loads(z.read('manifest.json'));assert len(m['files'])==15
 for f in m['files']:
  raw=z.read(f['path']);assert len(raw)==f['bytes'] and sha(raw)==f['sha256']
 b=read_zip(masters_zip,m['source_archives']['B03-r1']);meta=json.loads(z.read('placement-study.json'));base_raw=z.read('clean-concept.png');source=Image.open(io.BytesIO(base_raw));icc=source.info.get('icc_profile');base=source.convert('RGBA');assert base.size==(2048,1143)
 original=Image.open(io.BytesIO(z.read('review/character-placement-native.png'))).convert('RGB');a_list=meta['actors'];master={}
 for a in a_list:
  raw=b.read('masters/'+a['id']+'.png');assert sha(raw)==a['source_sha256'];master[a['id']]=Image.open(io.BytesIO(raw)).convert('RGBA')
 evidence={'status':'visual-scale diagnostic only; not approved scene or independent redraw','concept_archive_sha256':sha(concept_zip.read_bytes()),'clean_concept_sha256':sha(base_raw),'master_archive_sha256':sha(masters_zip.read_bytes()),'unchanged_clean_canvas':list(base.size),'variants':[],'creative_acceptance':False,'production_navigation':False,'limitations':'Existing exact high-resolution original poses are directly re-exported, not enlarged low-resolution miniatures. Foot positions remain identical for comparison. Scale proposals are manually chosen visual hypotheses, not calibrated physical perspective, collision or motion clearance. Shadow magnification provisional. All props/furniture in flattened concept remain baked; no independent occlusion masks or runtime integration. No external generation, paid credits or original file edits.'}
 variants=[('A-current',[210,210,100]),('B-intermediate',[330,300,150]),('C-furniture-scale',[400,350,175])]
 for key,heights in variants:
  canvas=base.copy();records=[]
  for a,h in sorted(zip(a_list,heights),key=lambda t:t[0]['position'][1]):
   ratio=h/a['visible_height'];s=a['shadow_proposal'];raw=z.read(s['source']);assert sha(raw)==s['sha256'];sh=Image.open(io.BytesIO(raw)).convert('RGBA');ss=s['scale']*ratio;sh=sh.resize(tuple(round(v*ss) for v in sh.size),Image.Resampling.LANCZOS);x,y=a['position'];canvas.alpha_composite(sh,(x-round(s['anchor'][0]*ss),y-round(s['anchor'][1]*ss)))
   if key=='A-current':
    raw=z.read(a['path']);assert sha(raw)==a['sha256'];sprite=Image.open(io.BytesIO(raw)).convert('RGBA');anchor=a['anchor']
   else:
    im=master[a['id']];im=im.crop(im.getbbox());sprite=im.resize((round(im.width*h/im.height),h),Image.Resampling.LANCZOS);anchor=[sprite.width//2,sprite.height]
   dx,dy=x-anchor[0],y-anchor[1];assert dx>=0 and dy>=0 and dx+sprite.width<=base.width and dy+sprite.height<=base.height
   canvas.alpha_composite(sprite,(dx,dy));r=sprite.getbbox();records.append(dict(id=a['id'],role=a.get('role'),position=a['position'],target_height=h,actual_alpha_height=r[3]-r[1],sprite_size=list(sprite.size),source_master_sha256=a['source_sha256'],bounds=[dx+r[0],dy+r[1],dx+r[2],dy+r[3]],shadow_scale=ss))
  if key=='A-current':assert canvas.convert('RGB').tobytes()==original.tobytes(),'independent original reconstruction differs'
  path=out/(key+'.png');canvas.convert('RGB').save(path,icc_profile=icc)
  evidence['variants'].append(dict(id=key,path=path.name,sha256=sha(path.read_bytes()),actors=records))
 # Full compositions in a consistent 2x2 display board, no crop/retouch of artwork.
 tile=1000;h=round(tile*base.height/base.width);gap=24;label=72;pad=24
 board=Image.new('RGB',(2*tile+gap+2*pad,2*(h+label)+gap+2*pad),(30,35,41));d=ImageDraw.Draw(board)
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',27);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
 items=[(base,'ART-H clean composition','Original delivered concept · 2048 × 1143'),(Image.open(out/'A-current.png'),'A · Current scale','210 / 210 / 100 px · exact Art overlay'),(Image.open(out/'B-intermediate.png'),'B · Moderate scale','330 / 300 / 150 px · direct master export'),(Image.open(out/'C-furniture-scale.png'),'C · Larger furniture-scale study','400 / 350 / 175 px · direct master export')]
 for i,(im,title,sub) in enumerate(items):
  x=pad+(i%2)*(tile+gap);y=pad+(i//2)*(h+label+gap);d.text((x,y),title,font=font,fill=(249,240,222));d.text((x,y+35),sub,font=small,fill=(191,203,211));board.paste(im.convert('RGB').resize((tile,h),Image.Resampling.LANCZOS),(x,y+label))
 board.save(out/'scale-comparison.png');evidence['comparison_sha256']=sha((out/'scale-comparison.png').read_bytes());(out/'scale-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n');return evidence
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('concept_zip',type=Path);p.add_argument('masters_zip',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(build(a.concept_zip,a.masters_zip,a.out),indent=2))
