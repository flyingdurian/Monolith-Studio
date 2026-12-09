"""Pinned multi-bay Master03 staging transport. No inference of live presence."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import json,re
from master02 import PROJECT,SIZE,BAYS,bounded,intersects,require,digest
from master02_placement import MASTER_SHA
from master02_layer01 import png_size
from master03_review import Master03Review,ASSETS,RECT,INSERT,CHARACTER
from master02_seated import STATES

ALL_BAYS=(*BAYS,'director-office')
SCREEN_STATES=('neutral','working','review','blocked','delivered','decision')
ID=re.compile(r'^[a-z][a-z0-9-]{0,63}$')
HASH=re.compile(r'^[a-f0-9]{64}$')
FILENAME=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,180}\.png$')

def identifier(v):return isinstance(v,str) and ID.fullmatch(v) is not None

def load_stage(path,pin):
    require(isinstance(pin,str) and HASH.fullmatch(pin),'explicit reviewed stage archive SHA256 required')
    raw=Path(path).read_bytes();require(len(raw)<=64*1024*1024 and digest(raw)==pin,'stage archive pin/budget')
    files={};bays={};used=set();identities=set();rectangles=[];labels=[]
    with ZipFile(BytesIO(raw)) as z:
        info=z.infolist();names=[v.filename for v in info]
        require(len(names)==len(set(names)) and len(names)<=300 and all(not v.is_dir() and (v.filename=='stage.json' or FILENAME.fullmatch(v.filename)) and v.file_size<=8*1024*1024 for v in info),'stage flat members')
        require(sum(v.file_size for v in info)<=64*1024*1024,'stage decoded ZIP budget')
        require(z.testzip() is None,'stage archive CRC')
        payload=z.read('stage.json');require(len(payload)<=128*1024,'stage manifest budget');m=json.loads(payload)
        require(isinstance(m,dict) and set(m)=={'version','project','source_sha256','bays'} and m['version']=='master-03-stage-1' and m['project']==PROJECT and m['source_sha256']==MASTER_SHA,'stage source contract')
        require(isinstance(m['bays'],dict) and set(m['bays'])==set(ALL_BAYS),'every physical bay and Director geometry required')
        def asset(key,entry,size):
            require(isinstance(entry,dict) and set(entry)=={'file','sha256'},'stage asset entry')
            name,h=entry['file'],entry['sha256']
            require(isinstance(name,str) and FILENAME.fullmatch(name) and name in names and name not in used and isinstance(h,str) and HASH.fullmatch(h),'distinct pinned stage PNG')
            data=z.read(name);require(digest(data)==h,'stage PNG pin');png_size(data,size,6)
            files[key]=data;used.add(name);return dict(asset=key,size=list(size),sha256=h)
        for bay in ALL_BAYS:
            b=m['bays'][bay]
            require(isinstance(b,dict) and set(b)=={'room','role','character','rect','label','insert','states','screens'},'exact bay fields')
            room,role,character=b['room'],b['role'],b['character']
            require((room is None or identifier(room)) and (role is None or identifier(role)) and (character is None or identifier(character)),'bay identity')
            require(room is not None or role is None,'unallocated bay has no role')
            r,label,insert=b['rect'],b['label'],b['insert']
            require(bounded(r,[0,0,*SIZE]) and bounded(label,[0,0,*r[2:]]),'native bay and label geometry')
            require(not any(intersects(r,q) for q in rectangles),'bay rectangles overlap');rectangles.append(r)
            labels.append([r[0]+label[0],r[1]+label[1],*label[2:]])
            states,screens=b['states'],b['screens']
            require(isinstance(states,dict) and set(states)<=set(STATES)|{'thinking','idle','typing','sleeping','happy','concerned'},'unknown seated state')
            require(isinstance(screens,list) and len(screens)<=3,'screen count')
            require(not states or (role is not None and character is not None and 'neutral' in states and bounded(insert,[0,0,*r[2:]]) and not intersects(insert,label)),'seated pack and safe label')
            require(bool(states)==bool(character) and (bool(states) or insert is None),'no fabricated character or insert')
            if character:
                require(character not in identities,'duplicate character identity');identities.add(character)
            require(role is not None or not screens,'unassigned bay has no screen activity')
            screen_entries=[];screen_rects=[]
            for i,screen in enumerate(screens):
                require(isinstance(screen,dict) and set(screen)=={'rect','states'},'screen fields')
                sr,ss=screen['rect'],screen['states']
                require(bounded(sr,[0,0,*r[2:]]) and not intersects(sr,label) and not any(intersects(sr,v) for v in screen_rects),'screen bounds/overlap')
                require(isinstance(ss,dict) and 'neutral' in ss and set(ss)<=set(SCREEN_STATES),'screen state vocabulary')
                screen_rects.append(sr);screen_entries.append(dict(rect=sr,states={k:asset('stage-'+bay+'-screen-'+str(i)+'-'+k,v,sr[2:]) for k,v in ss.items()}))
            if bay=='lower-2':
                require(r==RECT and insert==INSERT and character==CHARACTER and role=='art' and room=='office-2','preserve exact validated Art pair geometry')
                for k in ('neutral','focused'):require(k in states and states[k].get('sha256')==ASSETS['seated-state-'+k][1],'preserve exact validated Art pair bytes')
            bays[bay]=dict(room=room,role=role,character=character,rect=r,label=label,insert=insert,
                states={k:asset('stage-'+bay+'-state-'+k,v,insert[2:]) for k,v in states.items()},screens=screen_entries)
        require(set(names)==used|{'stage.json'},'unbound stage member')
    return files,dict(version=m['version'],project=PROJECT,source_sha256=MASTER_SHA,archive_sha256=pin,bays=bays,activity_telemetry=False)

def stage_binding(bay,entry,directory):
    if not isinstance(directory,dict) or directory.get('project')!=PROJECT:return False
    m=directory.get('master02') or {}
    if m.get('version')!='master-03' or m.get('source_sha256')!=MASTER_SHA:return False
    room=m.get('director') if bay=='director-office' else (m.get('bays') or {}).get(bay)
    if bay not in ALL_BAYS or room!=entry['room']:return False
    if room is None:return entry['role'] is None
    matches=[r for r in directory.get('rooms',[]) if r.get('id')==room]
    return len(matches)==1 and matches[0].get('roles')==([entry['role']] if entry['role'] else [])

class StageReview(Master03Review):
    def __init__(self,base_archive,stage_archive,stage_sha):
        super().__init__(base_archive)
        files,stage=load_stage(stage_archive,stage_sha);self.files.update(files);self.public['stage']=stage
        self.stage_keys={}
        for bay,b in stage['bays'].items():
            for v in list(b['states'].values())+[v for screen in b['screens'] for v in screen['states'].values()]:self.stage_keys[v['asset']]=bay
    def view(self,project,directory=None):
        out=super().view(project,directory)
        if out is not None:
            out['stage']['bays']={k:b for k,b in out['stage']['bays'].items() if stage_binding(k,b,directory)}
        return out
    def asset(self,project,key,directory=None):
        if key.startswith('stage-'):
            bay=self.stage_keys.get(key)
            if not bay or not stage_binding(bay,self.public['stage']['bays'][bay],directory):return None
        return super().asset(project,key,directory)
