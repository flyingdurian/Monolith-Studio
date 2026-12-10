"""Private Overtime registry projection. No arbitrary URL, path or repo reads."""
import json,re,hashlib
PROJECT='flyingdurian/Overtime-Restaurant'
REGISTRY='assets/registry.json'
HEX40=re.compile(r'^[0-9a-f]{40}$')
HEX64=re.compile(r'^[0-9a-f]{64}$')
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$')
MAX_IMAGE=2*1024*1024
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
            if not isinstance(path,str) or len(path)>300 or not re.search(r'\.(png|jpe?g|webp)$',path,re.I):continue
            size=f.get('bytes');digest=f.get('sha256');blob=f.get('gitBlob');ref=f.get('ref')
            valid_hash=isinstance(digest,str) and HEX64.fullmatch(digest)
            valid_path=path.startswith('studio/') and all(p not in ('','.','..') for p in path.split('/')) and '\\' not in path
            published=(f.get('storage')=='published-repo' and type(size) is int and 0<size<=MAX_IMAGE and valid_hash and valid_path and isinstance(blob,str) and HEX40.fullmatch(blob) and isinstance(ref,str) and HEX40.fullmatch(ref))
            images.append(dict(index=i,name=path.split('/')[-1],storage='repo-image' if published else 'not-inline',bytes=size if type(size) is int else None,sha256=digest if valid_hash else None,blob=blob if published else None,ref=ref if published else None))
        def field(k,n=1000):
            v=row.get(k);return v[:n] if isinstance(v,str) else ''
        pr=row.get('pullRequest');pack=row.get('package');lib=pack.get('path') if isinstance(pack,dict) else None
        result.append(dict(id=key,owner=field('owner',80),kind=field('kind',160),approval=field('approval'),storage=field('storage',100),next=field('next'),pr=pr if type(pr) is int and 0<pr<100000 else None,library=lib[:300] if isinstance(lib,str) and lib.startswith('/Overtime Restaurant/') else None,images=images))
    return result
def registry_at(fetch,sha):
    if not isinstance(sha,str) or not HEX40.fullmatch(sha):raise ValueError('Registry commit')
    return project_registry(fetch('https://raw.githubusercontent.com/'+PROJECT+'/'+sha+'/studio/'+REGISTRY))
def preview(fetch,sha,key,index):
    rows=registry_at(fetch,sha)
    matches=[f for r in rows if r['id']==key for f in r['images'] if f['index']==index and f['storage']=='repo-image']
    if len(matches)!=1:raise ValueError('Image not eligible')
    f=matches[0]
    data=fetch('https://api.github.com/repos/'+PROJECT+'/git/blobs/'+f['blob'])
    if not isinstance(data,bytes) or len(data)!=f['bytes'] or hashlib.sha256(data).hexdigest()!=f['sha256'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=f['blob']:raise ValueError('Image integrity')
    if data.startswith(b'\x89PNG\r\n\x1a\n'):mime='image/png';ext=('.png',)
    elif data.startswith(b'\xff\xd8\xff'):mime='image/jpeg';ext=('.jpg','.jpeg')
    elif data[:4]==b'RIFF' and data[8:12]==b'WEBP':mime='image/webp';ext=('.webp',)
    else:raise ValueError('Unsupported image type')
    if not f['name'].lower().endswith(ext):raise ValueError('Image extension mismatch')
    return mime,data
