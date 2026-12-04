"""MON-ART-001: edit the pixel clusters in source.json; rebuild with Python/Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw
import json, hashlib
ROOT=Path(__file__).resolve().parent
src=json.loads((ROOT/'source.json').read_text()); pal={k:tuple(bytes.fromhex(v if len(v)==8 else v+'ff')) for k,v in src['palette'].items()}
P=ROOT/'exports'; P.mkdir(exist_ok=True)
R=ROOT/'review'; R.mkdir(exist_ok=True)
def pixel(rows, size=(32,32), x=0,y=0):
    im=Image.new('RGBA',size)
    for j,row in enumerate(rows):
        for i,c in enumerate(row):
            if c!='.': im.putpixel((x+i,y+j),pal[c])
    return im
def director(n):
    rows=src['director'][:]
    if n in (4,5):
        rows[9]=rows[9].replace('of','gg' if n==4 else 'gf')
    if n in (2,3,4):
        # Shift head up, then bridge neck; keep the feet and collar anchored.
        rows=src['director'][:]
        if n==4: rows[9]=rows[9].replace('of','gg')
        rows=rows[:15]+[rows[14]]+rows[15:]
        return pixel(rows,x=5,y=1)
    return pixel(rows,x=5,y=2)
frames=[director(n) for n in range(8)]
atlas=Image.new('RGBA',(256,32))
for n,im in enumerate(frames): atlas.paste(im,(n*32,0))
atlas.save(P/'director-idle.png',optimize=True)
props={}
for name,rows in src['props'].items():
    w=max(map(len,rows)); im=pixel(rows,x=(32-w)//2,y=29-len(rows)); props[name]=im; im.save(P/(name+'.png'),optimize=True)
# Contact sheet uses native source pixels; only the canvas has opaque background.
contact=Image.new('RGBA',(256,72),'#d6bda0'); d=ImageDraw.Draw(contact)
for n,im in enumerate(frames):
    d.rectangle((n*32,0,n*32+31,31),fill='#c4b2a0' if n%2 else '#dccab2');contact.alpha_composite(im,(n*32,0))
for n,im in enumerate(props.values()):
    d.rectangle((n*32,40,n*32+31,71),fill='#c4b2a0' if n%2 else '#dccab2');contact.alpha_composite(im,(n*32,40))
# Palette strip at right, no UI or signage.
for n,c in enumerate('oHLSftTuUwaAMi'):
    x=166+(n%7)*12;y=44+(n//7)*12;d.rectangle((x,y,x+10,y+10),fill=pal[c])
contact=contact.convert('RGB').quantize(colors=64);contact.save(R/'contact-1x.png',optimize=True);contact.resize((1024,288),Image.Resampling.NEAREST).save(R/'contact-4x.png',optimize=True)
# Original test vignette: tabletop-only illustrative furniture, not a runtime asset.
scene=Image.new('RGBA',(128,80),'#bca48b'); d=ImageDraw.Draw(scene)
# Warm wall, baseboard, plank floor; deliberate low-contrast background.
d.rectangle((0,0,127,25),fill='#b4a28b');d.rectangle((0,23,127,25),fill='#8f7665');d.rectangle((0,26,127,79),fill='#c6a786')
for y in (37,49,61,73):
    d.line((0,y,127,y),fill='#ad8c72')
    for x in range((y%24)*2,128,32):d.line((x,y,x,y+11),fill='#b79779')
# Desk shadow and timber construction: fixed integer pixel clusters.
d.rectangle((33,57,119,63),fill='#a88b72');d.rectangle((39,43,44,60),fill='#694b40');d.rectangle((110,43,115,60),fill='#694b40');d.rectangle((34,39,120,49),fill='#694b40');d.rectangle((36,40,118,46),fill='#aa754c');d.rectangle((37,40,117,41),fill='#dfaf76');d.rectangle((33,26,121,40),fill='#694b40');d.rectangle((35,27,119,38),fill='#d3a26b');d.line((36,28,118,28),fill='#ebc48e');d.line((36,37,118,37),fill='#b17e53')
# Arrange the tiny props across two surfaces; keep each object distinguishable.
scene.alpha_composite(frames[0],(4,30));scene.alpha_composite(props['clipboard'],(30,10));scene.alpha_composite(props['inbox'],(51,10));scene.alpha_composite(props['outbox'],(82,10));
# Side table for stamp and pending papers.
d.rectangle((75,64,121,71),fill='#694b40');d.rectangle((77,65,119,68),fill='#aa754c');d.rectangle((79,70,82,77),fill='#694b40');d.rectangle((114,70,117,77),fill='#694b40');d.rectangle((74,53,122,64),fill='#694b40');d.rectangle((76,54,120,62),fill='#d3a26b');d.line((77,55,119,55),fill='#ebc48e');scene.alpha_composite(props['stamp'],(69,35));scene.alpha_composite(props['pending-paper'],(91,35))
scene=scene.convert('RGB').quantize(colors=64);scene.save(R/'style-1x.png',optimize=True);scene.resize((512,320),Image.Resampling.NEAREST).save(R/'style-4x.png',optimize=True)
# Strict export checks.
for name,im in [('director-idle',atlas),*props.items()]:
    actual=Image.open(P/(name+'.png'));assert actual.mode=='RGBA';assert actual.size==((256,32) if name=='director-idle' else (32,32));assert set(actual.getchannel('A').tobytes())=={0,255}
    for n in range(8 if name=='director-idle' else 1):
        f=actual.crop((32*n,0,32*n+32,32));b=f.getbbox();assert b and b[0]>0 and b[1]>0 and b[2]<32 and b[3]<=32
assert all(im.crop((0,29,32,32)).tobytes()==frames[0].crop((0,29,32,32)).tobytes() for im in frames)
for stem in ('contact','style'):
    a=Image.open(R/(stem+'-1x.png'));b=Image.open(R/(stem+'-4x.png'));assert a.resize(b.size,Image.Resampling.NEAREST).tobytes()==b.tobytes()
print('PASS: RGBA, binary alpha, dimensions, nonempty cells, bounds, locked soles, exact nearest-neighbor review sheets.')
