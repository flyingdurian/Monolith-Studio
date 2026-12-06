"""Prepare the exact two native cutaway crops, without repainting or rescaling.
Developer-side only. Rectangles are inspection regions, not collision geometry.
"""
import hashlib,json
from pathlib import Path

SOURCE_SHA='ce091ec9b3f4490ea38b29b19a630720af2fe4597febef9cf0b47f85318f4fce'
CROPS={'floor-1':(0,0,1536,502),'floor-2':(0,508,1536,1024)}
# Actual visible desks and common spaces, traced against the native sheet.
REGIONS={
    'floor-1':{
        'office-1':[150,17,226,142], 'office-2':[411,17,225,142],
        'office-3':[676,17,210,142], 'office-4':[935,17,215,142],
        'office-5':[1191,17,204,142], 'director-office':[83,235,274,212],
        'floor-1-hub':[394,236,521,239], 'lounge':[935,279,225,175],
        'meeting-room':[1198,235,290,211]},
    'floor-2':{
        'office-6':[150,17,226,143], 'office-7':[410,17,226,143],
        'office-8':[672,17,214,143], 'office-9':[934,17,216,143],
        'office-10':[1190,17,205,143], 'floor-2-hub':[649,222,269,265],
        'floor-2-break-area':[79,238,545,231], 'kitchen':[968,235,505,236]}}
PROJECT='flyingdurian/stickman-vancouver'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')
def prepare(sheet, catalog_path):
    from PIL import Image,ImageChops
    sheet,catalog_path=Path(sheet),Path(catalog_path)
    raw=sheet.read_bytes()
    if sha(raw)!=SOURCE_SHA:raise ValueError('Exact approved-scope source sheet required')
    catalog=json.loads(catalog_path.read_bytes())
    if catalog['project']!=PROJECT or catalog['capacity']!=10 or catalog.get('overviews'):raise ValueError('Expected exact ten-agent catalog before cutaways')
    image=Image.open(sheet);image.load()
    if image.size!=(1536,1024) or image.convert('RGBA').getchannel('A').getextrema()!=(255,255):raise ValueError('Complete opaque native sheet required')
    image=image.convert('RGB'); entries={};evidence={}
    for floor,box in CROPS.items():
        ident='cutaway-'+floor;folder=catalog_path.parent/ident;folder.mkdir(exist_ok=False)
        crop=image.crop(box);w,h=crop.size;path=folder/'base.png';crop.save(path)
        check=Image.open(path).convert('RGB')
        if ImageChops.difference(crop,check).getbbox():raise ValueError('Native crop reconstruction mismatch')
        digest=sha(path.read_bytes());asset=dict(id='base',path='base.png',size=[w,h],sha256=digest,filter='linear',license='Private Monolith project review; no redistribution',provenance='Native unrescaled crop of developer-generated character-free sheet SHA256 '+SOURCE_SHA+'; source pixels preserved')
        scene=dict(version='1.1',id=ident,project=PROJECT,size=[w,h],assets=[asset],layers=[dict(asset='base',rect=[0,0,w,h],z=0)],actors=[],hotspots=[],walkable=[],navigation=dict(nodes=[],edges=[]),review_mode='static-internal')
        b=encode(scene);(folder/'scene.json').write_bytes(b);entries[floor]=dict(directory=ident,scene_sha256=sha(b),regions=[dict(room=k,rect=v) for k,v in REGIONS[floor].items()]);evidence[floor]=dict(crop=list(box),size=[w,h],opaque_pixels=w*h,sha256=digest,scene_sha256=sha(b),region_count=len(REGIONS[floor]),exact_native_pixels=True)
    catalog['overviews']=entries;catalog_path.write_bytes(encode(catalog))
    result=dict(source_sha256=SOURCE_SHA,source_size=[1536,1024],floors=evidence,excluded_divider_rows=[502,508],characters=False,identity_baked=False,physical_clearance_verified=False,artwork_status='review-only',limitations='Separate floor overview artwork, not physically calibrated to detailed rooms; furniture/lighting baked; no character poses, movement or live occupancy; kitchen on floor 2.')
    (catalog_path.parent/'cutaway-verification.json').write_bytes(encode(result));return result
