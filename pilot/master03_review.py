"""Pinned revised-master role-bound seated pair; private review, not telemetry."""
from copy import deepcopy
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
from master02 import PROJECT,SIZE,SOURCE_SHA,digest,require
from master02_placement import MASTER_SHA
from master02_layer01 import png_size
from master02_seated import binding_matches

ARCHIVE_SHA='cd33c0d54e56385b5e3b2da7c0cb4375958a3efa27f41b397cfb85758027ccb5'
MANIFEST_SHA='a8cc9d3ebbde24cd0f46ea074bd242df3a80db91caf971394b02b950b1c502e7'
RECT=[455,573,260,151]
INSERT=[35,28,180,123]
SEAT=[113,112]
CHARACTER='cat-eared-pixel-art-director'
ASSETS={
 'approved-base':('sources/master.png',MASTER_SHA,SIZE,2),
 'seated-empty':('empty.png','afe2ff3a49352c4a2726a11f8c85da3b65da36ed466ba672034055ce685e2d27',(260,151),2),
 'seated-state-neutral':('neutral.png','b1f13845889a7711a4fac52fbc61149759d184adb8302e36249f9ebf7c4e0b34',(180,123),6),
 'seated-state-focused':('focused.png','11ed9891a17d92b82fa67f9acaba68fadc03a6fc10dbcef9f19fb523f1a5c12d',(180,123),6),
}
def expected_manifest():
    def entry(key):
        name,h,_,_=ASSETS[key];return dict(file=name,sha256=h)
    return dict(version='master-03-seated-1',project=PROJECT,source_sha256=MASTER_SHA,
        bay='lower-2',room='office-2',role='art',character=CHARACTER,rect=RECT,insert=INSERT,seat=SEAT,
        empty=entry('seated-empty'),screens=[],states={state:entry('seated-state-'+state) for state in ('neutral','focused')},occlusion='pre-resolved')

class Master03Review:
    project=PROJECT
    def __init__(self,archive):
        raw=Path(archive).read_bytes()
        require(digest(raw)==ARCHIVE_SHA,'Master03 exact reviewed archive pin')
        self.files={};entries={}
        with ZipFile(BytesIO(raw)) as z:
            names=z.namelist()
            require(len(names)==len(set(names))==24 and z.testzip() is None,'Master03 archive CRC')
            manifest=z.read('manifest.json')
            require(digest(manifest)==MANIFEST_SHA and json.loads(manifest)==expected_manifest(),'Master03 manifest pin and exact contract')
            for key,(name,h,size,kind) in ASSETS.items():
                data=z.read(name);require(digest(data)==h,'Master03 asset pin: '+key);png_size(data,size,kind)
                self.files[key]=data;entries[key]=dict(asset=key,sha256=h,size=list(size))
        seated=deepcopy(expected_manifest())
        seated.update(empty=entries['seated-empty'],states={state:entries['seated-state-'+state] for state in ('neutral','focused')},
            manifest_sha256=MANIFEST_SHA,review_only=True,activity_telemetry=False,glass='opaque-holdout',delivery_sha256=ARCHIVE_SHA)
        self.public=dict(project=PROJECT,version='master-02-review-1',size=list(SIZE),source_sha256=MASTER_SHA,base='approved-base',slice=None,
            seated=seated,activity_telemetry=False,production_navigation=False)
    def project_directory(self,directory):
        # Logical office allocation is preserved; version only the active visual projection.
        if not isinstance(directory,dict) or directory.get('project')!=PROJECT:return directory
        m=directory.get('master02') or {}
        if m.get('version')!='master-02' or m.get('source_sha256')!=SOURCE_SHA:return directory
        d=deepcopy(directory);d['master02'].update(version='master-03',source_sha256=self.public['source_sha256'])
        return d
    def bound(self,directory):
        return isinstance(directory,dict) and (directory.get('master02') or {}).get('version')=='master-03' and binding_matches(self.public['seated'],directory)
    def view(self,project,directory=None):
        if project!=self.project:return None
        out=deepcopy(self.public)
        if not self.bound(directory):out.pop('seated')
        return out
    def asset(self,project,key,directory=None):
        if project!=self.project:return None
        if key.startswith('seated-') and not self.bound(directory):return None
        return self.files.get(key)
