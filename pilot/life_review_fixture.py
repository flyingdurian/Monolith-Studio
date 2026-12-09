"""Public synthetic test data only. Never include private art in CI."""
import json,struct,zlib
from hashlib import sha256
from pathlib import Path
from life_review import PROJECT,ASSETS

def png(size,rgba):
    w,h=size
    def chunk(k,data):
        return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(rgba)*w)*h))+chunk(b'IEND',b'')

def synthetic(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    m=dict(version=1,project=PROJECT,review_only=True,telemetry=False,size=[1672,941],actors={
        'lead':dict(rect=[1255,135,170,112],frames=['lead.png']),
        'director':dict(rect=[615,135,121,64],frames=['director.png']),
        'pixel-art':dict(rect=[490,601,180,123],frames=['art-open.png','art-half.png','art-closed.png','art-half.png'],timing_ms=[3600,70,100,70])},assets={})
    for i,(name,size) in enumerate(ASSETS.items()):
        data=png(size,[30+i*25,75+i*10,100+i*12,255]);(root/name).write_bytes(data)
        m['assets'][name]=dict(sha256=sha256(data).hexdigest(),bytes=len(data))
    data=json.dumps(m).encode();(root/'manifest.json').write_bytes(data)
    return sha256(data).hexdigest()
