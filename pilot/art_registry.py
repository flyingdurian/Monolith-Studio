"""Local, immutable batch catalogue and explicit internal-review selection.
Registry records are technical observations, not creative acceptance or work-order completion.
"""
import argparse,json,sqlite3,tempfile
from contextlib import closing
from pathlib import Path
from art_intake import intake,digest,require,BATCH,SHA,MAX_BYTES
from art_decisions import DECISIONS,REJECTED_TEXTURES,HELD_ARCHIVES,HELD_TEXTURES,HOLD_EVIDENCE,motion_hold,check_runtime_pack
from scene_pack import ScenePack
from engine import NOW

def inventory(pack):
    if not pack:return None
    actors=[]
    for a in pack.public['actors']:
        clips={}
        for name,c in a['clips'].items():
            frames=c['frames']
            clips[name]={'asset':c['asset'],'frames':len(frames),'distinct_rectangles':len({tuple(f['rect']) for f in frames}),'duration_ms':sum(f['ms'] for f in frames),'loop':c.get('loop',True),'stride':c.get('stride'),'frame_dimensions':sorted({tuple(f['rect'][2:]) for f in frames})}
        actors.append({'id':a.get('id',a.get('role')),'role':a.get('role'),'scale':a['scale'],'anchor':a['anchor'],'clips':clips,'expressions':sorted(a.get('portraits',{}))})
    return {'id':pack.public['id'],'size':pack.public['size'],'assets':{k:digest(v) for k,v in pack.files.items()},'actors':actors,'layers':len(pack.public['layers']),'hotspots':len(pack.public['hotspots']),'navigation_nodes':len(pack.public.get('navigation',{}).get('nodes',[]))}

def disposition(row):
    """Known decisions are applied at read time, not frozen in the intake receipt."""
    known=DECISIONS.get(row['archive_sha256'])
    scene=row.get('scene')
    blocked=bool(known or (scene and (scene['id'] in {x['scene'] for x in DECISIONS.values()} or set(scene['assets'].values())&REJECTED_TEXTURES)))
    hold=bool(row['archive_sha256'] in HELD_ARCHIVES or (scene and (set(scene['assets'].values())&HELD_TEXTURES or motion_hold(scene['actors'],scene['navigation_nodes']))))
    return {**row,'creative_status':'rejected' if blocked else 'review-only','creative_evidence':known.get('evidence') if known else HOLD_EVIDENCE if hold else None,'runtime_hold':hold,'review_selectable':bool(scene and not blocked and not hold)}

class Registry:
    def __init__(self,store):
        self.store=Path(store).resolve();self.store.mkdir(parents=True,exist_ok=True)
        self.path=self.store/'registry.sqlite'
        with closing(sqlite3.connect(self.path)) as db,db:
            db.executescript("""CREATE TABLE IF NOT EXISTS batches(project TEXT NOT NULL,id TEXT NOT NULL,sha TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(project,id),UNIQUE(project,sha));
            CREATE TABLE IF NOT EXISTS review_selection(project TEXT PRIMARY KEY,id TEXT NOT NULL,sha TEXT NOT NULL,selected_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS registry_events(id INTEGER PRIMARY KEY,project TEXT NOT NULL,at TEXT NOT NULL,kind TEXT NOT NULL,detail TEXT NOT NULL);""")
    def root(self,ident):
        require(isinstance(ident,str) and BATCH.fullmatch(ident),'Invalid batch ID')
        root=self.store/ident
        require(root.is_dir() and not root.is_symlink(),'Batch directory missing or linked')
        return root
    def verify(self,ident,sha):
        """Replay canonical intake in a scratch folder and compare installed bytes.
        Do not trust receipt.json or execute any archived source scripts.
        """
        require(isinstance(sha,str) and SHA.fullmatch(sha),'Expected ledger SHA-256 required')
        root=self.root(ident);archive=root/'archive.zip'
        require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=MAX_BYTES,'Missing or unsafe archive')
        with tempfile.TemporaryDirectory(prefix='monolith-registry-') as temp:
            receipt,expected=intake(archive,sha,Path(temp))
            require(receipt['id']==ident,'Archive ID does not match installed revision')
            m=json.loads((expected/'batch.json').read_text(encoding='utf-8'))
            for p in expected.rglob('*'):
                if not p.is_file() or p.name in ('receipt.json','archive.zip') and p.parent==expected:continue
                rel=p.relative_to(expected);actual=root/rel
                require(actual.is_file() and actual.resolve().is_relative_to(root) and not any(q.is_symlink() for q in [actual,*actual.parents] if q!=root and q.is_relative_to(root)), 'Missing or linked installed file: '+str(rel))
                require(actual.stat().st_size==p.stat().st_size and digest(actual.read_bytes())==digest(p.read_bytes()),'Installed file differs from verified archive: '+str(rel))
            # Extra scene.json on a source-only batch must not make it runnable.
            pack=ScenePack(root) if receipt['runtime_scene_validated'] else None
            return {'project':m['project'],'assignment':m['assignment'],'id':ident,'stage':m['stage'],'archive_sha256':sha,'archive_bytes':archive.stat().st_size,'verified_files':receipt['files_verified'],'technical_status':'archive-and-installed-files-verified','scene_manifest_sha256':digest((root/'scene.json').read_bytes()) if pack else None,'scene':inventory(pack)},pack
    def register(self,ident,sha):
        row,_=self.verify(ident,sha);project=row['project']
        with closing(sqlite3.connect(self.path)) as db,db:
            old=db.execute('SELECT sha,data FROM batches WHERE project=? AND id=?',(project,ident)).fetchone()
            if old:
                require(old[0]==sha,'Registry revision conflict; use new immutable revision')
                return disposition(json.loads(old[1]))
            row['verified_at']=NOW()
            db.execute('INSERT INTO batches VALUES(?,?,?,?)',(project,ident,sha,json.dumps(row)))
            db.execute('INSERT INTO registry_events(project,at,kind,detail) VALUES(?,?,?,?)',(project,NOW(),'verified',ident+' '+sha))
        return disposition(row)
    def receive(self,archive,sha):
        # Existing intake already rejects duplicate IDs. Reverify existing receipts explicitly with register.
        receipt,_=intake(archive,sha,self.store)
        return self.register(receipt['id'],sha)
    def list(self,project=None):
        with closing(sqlite3.connect(self.path)) as db:
            sql='SELECT data FROM batches';args=()
            if project is not None:sql+=' WHERE project=?';args=(project,)
            return [disposition(json.loads(x[0])) for x in db.execute(sql+' ORDER BY project,id',args)]
    def select(self,project,ident):
        # Explicit local engineering selection only. Never selects latest automatically.
        with closing(sqlite3.connect(self.path)) as db:
            old=db.execute('SELECT sha FROM batches WHERE project=? AND id=?',(project,ident)).fetchone()
        require(old is not None,'Register verified revision before selection')
        row,pack=self.verify(ident,old[0])
        require(row['project']==project and disposition(row)['review_selectable'],'Scene is not eligible for internal review')
        check_runtime_pack(pack)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('INSERT OR REPLACE INTO review_selection VALUES(?,?,?,?)',(project,ident,old[0],NOW()))
            db.execute('INSERT INTO registry_events(project,at,kind,detail) VALUES(?,?,?,?)',(project,NOW(),'review selected',ident+' '+old[0]))
        return disposition(row)
    def selections(self,project=None):
        with closing(sqlite3.connect(self.path)) as db:
            sql='SELECT project,id,sha,selected_at FROM review_selection';args=()
            if project is not None:sql+=' WHERE project=?';args=(project,)
            return [dict(project=p,id=i,archive_sha256=s,selected_at=t) for p,i,s,t in db.execute(sql,args)]
    def resolve(self):
        packs={}
        for entry in self.selections():
            row,pack=self.verify(entry['id'],entry['archive_sha256'])
            require(row['project']==entry['project'] and disposition(row)['review_selectable'],'Saved selection is no longer eligible; select another verified revision')
            check_runtime_pack(pack)
            packs[row['project']]=pack
        return packs
    def clear(self,project):
        with closing(sqlite3.connect(self.path)) as db,db:
            if db.execute('DELETE FROM review_selection WHERE project=?',(project,)).rowcount:
                db.execute('INSERT INTO registry_events(project,at,kind,detail) VALUES(?,?,?,?)',(project,NOW(),'review cleared','Local selection cleared'))
    def view(self,project):
        with closing(sqlite3.connect(self.path)) as db:
            events=[dict(at=a,kind=k,detail=d) for a,k,d in db.execute('SELECT at,kind,detail FROM registry_events WHERE project=? ORDER BY id DESC LIMIT 50',(project,))]
        return {'project':project,'batches':self.list(project),'saved_review_selection':self.selections(project),'events':events,'notice':'Local registry evidence; not current revalidation, creative acceptance or live agent activity.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--store',type=Path,default=Path(__file__).resolve().parent/'local-data'/'art-intake');sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('receive');a.add_argument('archive');a.add_argument('--sha256',required=True)
    a=sub.add_parser('register');a.add_argument('id');a.add_argument('--sha256',required=True)
    a=sub.add_parser('list');a.add_argument('--project')
    a=sub.add_parser('select');a.add_argument('project');a.add_argument('id')
    a=sub.add_parser('clear');a.add_argument('project')
    a=sub.add_parser('view');a.add_argument('project')
    args=p.parse_args();reg=Registry(args.store)
    if args.command=='receive':out=reg.receive(args.archive,args.sha256)
    elif args.command=='register':out=reg.register(args.id,args.sha256)
    elif args.command=='list':out=reg.list(args.project)
    elif args.command=='select':out=reg.select(args.project,args.id)
    elif args.command=='clear':reg.clear(args.project);out={'cleared':args.project}
    else:out=reg.view(args.project)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
