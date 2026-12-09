"""Opt-in isolated LIFE-ENGINE-01 review. No DB, network, mutable state or agent claims."""
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs
import json,struct
ROOT=Path(__file__).resolve().parent
PROJECT='flyingdurian/Monolith-Studio'
ASSETS={'base.png':(1672,941),'lead.png':(170,112),'art-open.png':(180,123),'art-half.png':(180,123),'art-closed.png':(180,123),'director.png':(121,64)}
# Exact private asset ledger pin from independent intake. A new candidate requires a new pin.
MANIFEST_PIN='d931826fab86ce931adf5dd5dc24f680ca897cbff97ae8fb0df08325f1f68636'
class LifeReview:
    def __init__(self,root):
        root=Path(root).resolve();raw=(root/'manifest.json').read_bytes()
        if sha256(raw).hexdigest()!=MANIFEST_PIN:raise ValueError('Review manifest mismatch')
        m=json.loads(raw);self.files={}
        if m.get('project')!=PROJECT or m.get('review_only') is not True or m.get('telemetry') is not False or set(m.get('assets',{}))!=set(ASSETS):raise ValueError('Invalid review scope')
        for name,size in ASSETS.items():
            path=(root/name).resolve()
            if root not in path.parents:raise ValueError('Asset escape')
            data=path.read_bytes();pin=m['assets'][name]
            if len(data)!=pin['bytes'] or len(data)>8*1024*1024 or sha256(data).hexdigest()!=pin['sha256'] or data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',data[16:24])!=size:raise ValueError('Review asset mismatch')
            self.files[name]=data
        self.files['manifest.json']=raw
    def route(self,path,query,method):
        if path!='/life-review' and not path.startswith('/life-review/'):return None
        try:scope=parse_qs(query,keep_blank_values=True,max_num_fields=16).get('project',[])
        except ValueError:scope=[]
        if method!='GET' or scope!=[PROJECT]:return '403 Forbidden','application/json',b'{"error":"Review scope required"}'
        if path=='/life-review':return '200 OK','text/html; charset=utf-8',(ROOT/'life_review.html').read_bytes()
        if path=='/life-review/app.js':return '200 OK','text/javascript; charset=utf-8',(ROOT/'life_review.js').read_bytes()
        key=path.removeprefix('/life-review/')
        if key in self.files:return '200 OK','application/json' if key=='manifest.json' else 'image/png',self.files[key]
        return '404 Not Found','application/json',b'{"error":"Review asset unavailable"}'
