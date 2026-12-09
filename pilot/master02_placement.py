"""Exact approved ART-PLACEMENT-02 visual benchmark, not role occupancy."""
from copy import deepcopy
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from master02 import PROJECT,SIZE,digest,require
from master02_layer01 import png_size

ARCHIVE_SHA='cc381febaf70eebe9c97129929c3fd703e55fdaa8278049254305e9ff10a5533'
MASTER_SHA='920be6454fd5b2006fb2c3d0382a785c40b8e9eb55194f3bb88ddadc6a2b910f'
RECT=(1295,574,270,150)
ASSETS={
 'approved-base':('polished_anime_office_neon_rainy_night.png',MASTER_SHA,SIZE,2),
 'placement-empty':('ART-PLACEMENT-02/empty-bay.png','cadbf7d388f6d4cdb614b9fa88d5a139678b85b15d6ac4433a38b64b30a43e1a',RECT[2:],2),
 'placement-focused':('ART-PLACEMENT-02/focused-visible-overlay.png','b9438bcf36263d98621297233ce78ec7e401cb910583d7511cfeb2d60c1aa16c',RECT[2:],6),
 'placement-proof':('ART-PLACEMENT-02/reference-fit-native.png','d0488683ea7ed17817ed233e9762f71cede1d93a2347c9fd19f6dc91615495e4',RECT[2:],2)
}
class Placement02Review:
    project=PROJECT
    def __init__(self,archive):
        raw=Path(archive).read_bytes()
        require(digest(raw)==ARCHIVE_SHA,'placement archive pin')
        self.files={};entries={}
        with ZipFile(BytesIO(raw)) as z:
            require(len(z.namelist())==15 and len(set(z.namelist()))==15 and z.testzip() is None,'placement archive members/CRC')
            for key,(name,sha,size,kind) in ASSETS.items():
                data=z.read(name);require(digest(data)==sha,'placement asset pin: '+key);png_size(data,size,kind)
                self.files[key]=data;entries[key]=dict(asset=key,sha256=sha,size=list(size))
        self.public=dict(project=PROJECT,version='master-02-review-1',size=list(SIZE),source_sha256=MASTER_SHA,base='approved-base',slice=None,
            activity_telemetry=False,production_navigation=False,placement=dict(version='placement-02-review-1',rect=list(RECT),physical_bay='lower-5',
            role_binding=False,glass='opaque-holdout',artwork_only=True,empty=entries['placement-empty'],focused=entries['placement-focused'],proof=entries['placement-proof']))
    def view(self,project,directory=None):
        return deepcopy(self.public) if project==self.project else None
    def asset(self,project,key,directory=None):
        return self.files.get(key) if project==self.project else None
