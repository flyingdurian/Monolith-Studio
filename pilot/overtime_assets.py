"""Private Overtime registry projection. No arbitrary URL, path or repo reads."""
import json,re,hashlib
from datetime import datetime,timezone
from pathlib import Path
PROJECT='flyingdurian/Overtime-Restaurant'
REGISTRY='assets/registry.json'
HEX40=re.compile(r'^[0-9a-f]{40}$')
HEX64=re.compile(r'^[0-9a-f]{64}$')
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$')
MAX_IMAGE=2*1024*1024
EXTENSIONS=r'\.(png|jpe?g|webp|wav|ogg|flac|mp3)$'
CACHE=Path(__file__).resolve().parent/'overtime_media_cache'
# Exact rejected roster packages and incomplete replacement review; no promotion to game gallery.
INELIGIBLE_PACKAGES=frozenset(('7634c809b273df20884f03bf33c2526497b1cc43df8a127101fc094839b27678','399af795462edfecb76a3019f21f50fdffdd1e0039e486a77982480ee88a1147','8b305a7bdf7515db3b65eae6b5fa630a39751706eb455dbc173d5573c8d082c4','d92b6a09a5d83db255446e0367a59d73dbf2849123fcf2ff472db23f3f95c439'))
def hex_value(value,pattern):return isinstance(value,str) and bool(pattern.fullmatch(value))
def eligible_member(row,f):
    if not isinstance(f,dict) or f.get('archive_sha256') in INELIGIBLE_PACKAGES:return False
    if f.get('storage')!='archive-preview':return not row.get('receipt_only')
    # Captured derivatives require exact package/member/commit provenance.
    pack=row.get('package_sha256')
    return (hex_value(pack,HEX64) and f.get('archive_sha256')==pack and
            hex_value(f.get('source_sha256'),HEX64) and hex_value(f.get('preview_commit'),HEX40) and
            hex_value(row.get('source_commit'),HEX40))
def eligible_rows(rows):
    return [dict(r,images=[f for f in r.get('images',[]) if eligible_member(r,f)]) for r in rows if isinstance(r,dict) and r.get('package_sha256') not in INELIGIBLE_PACKAGES]
def timestamp(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})',value):return None
    try:return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).isoformat()
    except ValueError:return None
def project_registry(raw):
    if not isinstance(raw,str) or len(raw.encode())>524288:raise ValueError('Registry budget')
    obj=json.loads(raw)
    rows=obj.get('entries') if isinstance(obj,dict) else None
    if not isinstance(rows,list) or len(rows)>150:raise ValueError('Registry shape')
    result=[];seen=set();total=0
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Entry shape')
        key=row.get('id')
        if not isinstance(key,str) or not ID.fullmatch(key) or key in seen:raise ValueError('Entry identity')
        seen.add(key)
        files=row.get('files',[])
        if not isinstance(files,list) or len(files)>300:raise ValueError('File shape')
        total+=len(files)
        if total>2000:raise ValueError('File budget')
        images=[]
        for i,f in enumerate(files):
            if not isinstance(f,dict):raise ValueError('File shape')
            path=f.get('path') or f.get('destination') or f.get('archiveMember')
            if not isinstance(path,str) or len(path)>300 or not re.search(EXTENSIONS,path,re.I):continue
            size=f.get('bytes');digest=f.get('sha256');blob=f.get('gitBlob');ref=f.get('ref')
            valid_hash=isinstance(digest,str) and HEX64.fullmatch(digest)
            valid_path=path.startswith('studio/') and all(p not in ('','.','..') for p in path.split('/')) and '\\' not in path
            published=(f.get('storage')=='published-repo' and type(size) is int and 0<size<=MAX_IMAGE and valid_hash and valid_path and isinstance(blob,str) and HEX40.fullmatch(blob) and isinstance(ref,str) and HEX40.fullmatch(ref))
            images.append(dict(index=i,name=path.split('/')[-1],media='audio' if re.search(r'\.(wav|ogg|flac|mp3)$',path,re.I) else 'image',storage='repo-image' if published else 'not-inline',bytes=size if type(size) is int else None,sha256=digest if valid_hash else None,blob=blob if published else None,ref=ref if published else None,archive_sha256=f.get('archive_sha256') or f.get('archiveSha256')))
        def field(k,n=1000):
            v=row.get(k);return v[:n] if isinstance(v,str) else ''
        pr=row.get('pullRequest');pack=row.get('package');lib=pack.get('path') if isinstance(pack,dict) else None
        result.append(dict(id=key,package_sha256=pack.get('sha256') if isinstance(pack,dict) and isinstance(pack.get('sha256'),str) and HEX64.fullmatch(pack['sha256']) else None,delivered_at=timestamp(row.get('delivered_at')),registered_at=timestamp(row.get('registered_at')),source_commit=field('sourceCommit',40),owner=field('owner',80),kind=field('kind',160),approval=field('approval'),storage=field('storage',100),next=field('next'),pr=pr if type(pr) is int and 0<pr<100000 else None,library=lib[:300] if isinstance(lib,str) and lib.startswith('/Overtime Restaurant/') else None,images=images))
    return eligible_rows(result)
def registry_at(fetch,sha):
    if not isinstance(sha,str) or not HEX40.fullmatch(sha):raise ValueError('Registry commit')
    return project_registry(fetch('https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/'+REGISTRY))
def merge_captured(rows,snapshot):
    """Only retain privately verified review copies while their exact source stays registered."""
    if not snapshot or snapshot.get('project')!=PROJECT:return rows
    old={r['id']:r for r in snapshot.get('assets',[]) if isinstance(r,dict) and 'id' in r}
    for row in rows:
        prev=old.get(row['id'])
        if not prev:continue
        # The stable registry ID preserves first-registration time even across source revisions.
        if not row.get('registered_at') and timestamp(prev.get('registered_at')):row['registered_at']=prev['registered_at']
        if not row.get('source_commit') or row['source_commit']!=prev.get('source_commit'):continue
        if not row.get('source_at') and timestamp(prev.get('source_at')):row['source_at']=prev['source_at']
        current_hashes={f.get('sha256') for f in row['images']}
        for f in prev.get('images',[]):
            if f.get('storage')!='archive-preview' or type(f.get('index')) is not int or not 900<=f['index']<=999:continue
            exact_package=bool(row.get('package_sha256') and row['package_sha256']==prev.get('package_sha256')==f.get('archive_sha256'))
            exact_member=f.get('source_sha256') in current_hashes and isinstance(f.get('source_sha256'),str) and HEX64.fullmatch(f['source_sha256'])
            if exact_package and eligible_member(row,f) and not any(x['index']==f['index'] for x in row['images']):row['images'].append(dict(f))
    return rows
def captured_receipts(rows,snapshot):
    """Library receipts are captured review evidence, never canonical registration."""
    if not snapshot or snapshot.get('project')!=PROJECT:return []
    registered={r.get('package_sha256') for r in rows if r.get('package_sha256')}
    seen={r.get('id') for r in rows}
    result=[]
    for r in eligible_rows(snapshot.get('library_receipts',[])):
        key=r.get('id');pack=r.get('package_sha256')
        if not isinstance(key,str) or not ID.fullmatch(key) or key in seen or not isinstance(pack,str) or not HEX64.fullmatch(pack) or pack in registered or r.get('receipt_only') is not True:continue
        seen.add(key);registered.add(pack);result.append(r)
    return result
def verified_media(f,data):
    if not isinstance(data,bytes) or len(data)!=f['bytes'] or hashlib.sha256(data).hexdigest()!=f['sha256'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=f['blob']:raise ValueError('Media integrity')
    if data.startswith(b'\x89PNG\r\n\x1a\n'):mime='image/png';ext=('.png',)
    elif data.startswith(b'\xff\xd8\xff'):mime='image/jpeg';ext=('.jpg','.jpeg')
    elif data[:4]==b'RIFF' and data[8:12]==b'WEBP':mime='image/webp';ext=('.webp',)
    elif data[:4]==b'RIFF' and data[8:12]==b'WAVE':mime='audio/wav';ext=('.wav',)
    elif data.startswith(b'OggS'):mime='audio/ogg';ext=('.ogg',)
    elif data.startswith(b'fLaC'):mime='audio/flac';ext=('.flac',)
    elif data.startswith(b'ID3') or len(data)>2 and data[0]==255 and data[1]&224==224:mime='audio/mpeg';ext=('.mp3',)
    else:raise ValueError('Unsupported media type')
    if not f['name'].lower().endswith(ext):raise ValueError('Media extension mismatch')
    return mime,data
def preview(fetch,sha,key,index,*,snapshot=None,cache=CACHE):
    if snapshot and snapshot.get('project')==PROJECT and snapshot.get('commit')==sha and isinstance(snapshot.get('assets'),list):
        rows=eligible_rows(snapshot['assets']);rows=rows+captured_receipts(rows,snapshot)
    else:
        if not callable(fetch):raise ValueError('Private reader unavailable')
        rows=merge_captured(registry_at(fetch,sha),snapshot)
    matches=[f for r in eligible_rows(rows) if r['id']==key for f in r['images'] if f['index']==index and f['storage'] in ('repo-image','archive-preview') and (f['storage']!='archive-preview' or f.get('preview_commit')==sha)]
    if len(matches)!=1:raise ValueError('Media not eligible')
    f=matches[0]
    if not isinstance(f.get('blob'),str) or not HEX40.fullmatch(f['blob']) or not isinstance(f.get('sha256'),str) or not HEX64.fullmatch(f['sha256']) or type(f.get('bytes')) is not int or not 0<f['bytes']<=MAX_IMAGE:raise ValueError('Media metadata')
    candidate=cache/f['sha256']
    if candidate.is_file():
        with candidate.open('rb') as handle:data=handle.read(MAX_IMAGE+1)
        return verified_media(f,data)
    if f['storage']=='archive-preview' or not callable(fetch):raise ValueError('Private cached review copy unavailable')
    return verified_media(f,fetch('https://api.github.com/repos/'+PROJECT+'/git/blobs/'+f['blob']))
