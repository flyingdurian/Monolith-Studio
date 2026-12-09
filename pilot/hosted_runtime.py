"""WEB-TEST-02 protected hosted boundary, pending real PostgreSQL/HTTPS acceptance.
The existing coordination engine runs on a request-local in-memory SQLite database.
Only a bounded logical snapshot is durable; a PostgreSQL row lock serializes requests.
No public fallback, local persistent filesystem, or remote GitHub writes.
"""
import base64,binascii,hashlib,hmac,json,re
from urllib.parse import urlsplit,parse_qs
from coordination import CoordinationStudio

MAX_SNAPSHOT=32*1024*1024
NAMESPACE='web-test02'
TABLES={
    'projects':('repo','data'),
    'history':('id','repo','at','kind','detail'),
    'records':('repo','key','data'),
}
SCHEMA_SQL="""CREATE TABLE IF NOT EXISTS monolith_hosted_test (
  namespace text PRIMARY KEY,
  snapshot bytea,
  revision bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now()
);"""

class PostgresStore:
    """Production adapter. Migration executed separately; never silently uses /tmp."""
    def __init__(self,connect):self.connect=connect
    def transact(self,operation):
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SET LOCAL lock_timeout = '8s'")
                cur.execute("SET LOCAL statement_timeout = '15s'")
                cur.execute("INSERT INTO monolith_hosted_test(namespace) VALUES (%s) ON CONFLICT DO NOTHING",(NAMESPACE,))
                cur.execute("SELECT snapshot FROM monolith_hosted_test WHERE namespace=%s FOR UPDATE",(NAMESPACE,))
                row=cur.fetchone()
                if row is None:raise RuntimeError('Durable test namespace unavailable')
                before=bytes(row[0]) if row[0] is not None else None
                after,response=operation(before)
                if after is not None and after!=before:
                    if len(after)>MAX_SNAPSHOT:raise ValueError('Snapshot budget exceeded')
                    cur.execute("UPDATE monolith_hosted_test SET snapshot=%s,revision=revision+1,updated_at=now() WHERE namespace=%s",(after,NAMESPACE))
                return response

def postgres_store(dsn):
    if not dsn:raise ValueError('Database is required')
    import psycopg, certifi
    # Binary libpq may resolve a system trust path absent from serverless images.
    # An explicit packaged Mozilla CA bundle preserves certificate and hostname checks.
    from pathlib import Path
    ca=certifi.where()
    if not Path(ca).is_file():raise ValueError('Packaged TLS root bundle unavailable')
    return PostgresStore(lambda:psycopg.connect(dsn,connect_timeout=5,sslmode='verify-full',sslrootcert=ca))

def export_snapshot(engine,allowed):
    data={}
    with engine.lock:
        for name,cols in TABLES.items():
            rows=[list(r) for r in engine.db.execute('SELECT '+','.join(cols)+' FROM '+name+' ORDER BY '+','.join(cols[:-1] if name=='records' else cols[:1]))]
            ri=cols.index('repo')
            if any(r[ri] not in allowed for r in rows):raise ValueError('Unapproved project in test snapshot')
            data[name]=rows
    raw=json.dumps({'version':1,'tables':data},ensure_ascii=False,separators=(',',':')).encode()
    if len(raw)>MAX_SNAPSHOT:raise ValueError('Snapshot budget exceeded')
    return raw

def restore_snapshot(engine,raw,allowed):
    if len(raw)>MAX_SNAPSHOT:raise ValueError('Snapshot budget exceeded')
    value=json.loads(raw)
    if not isinstance(value,dict) or set(value)!={'version','tables'} or value['version']!=1 or set(value['tables'])!=set(TABLES):raise ValueError('Invalid durable snapshot schema')
    with engine.lock,engine.db:
        for name,cols in TABLES.items():
            rows=value['tables'][name];ri=cols.index('repo')
            if not isinstance(rows,list) or any(not isinstance(r,list) or len(r)!=len(cols) or r[ri] not in allowed for r in rows):raise ValueError('Invalid snapshot rows')
            engine.db.executemany('INSERT INTO '+name+' ('+','.join(cols)+') VALUES ('+','.join('?' for _ in cols)+')',rows)
        if {r['repo'] for r in engine.list()}!=set(allowed):raise ValueError('Test project set mismatch')

class HostedApplication:
    """Owner authentication BEFORE any storage, project data or artwork is accessed."""
    def __init__(self,origin,secret,allowed,store,seed,make_app,overtime_reader=None,overtime_art=None,life_review=None):
        u=urlsplit(origin)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment or origin!='https://'+u.netloc:raise ValueError('Exact HTTPS origin required')
        if not isinstance(secret,str) or len(secret)<32 or len(secret)>256 or any(ord(c)<33 or ord(c)>126 for c in secret):raise ValueError('High-entropy owner secret required')
        if not allowed or any(not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',v) for v in allowed):raise ValueError('Explicit repository allowlist required')
        self.origin=origin;self.host=u.netloc;self.allowed=frozenset(allowed);self.store=store;self.seed=seed;self.make_app=make_app
        self.overtime_reader=overtime_reader;self.overtime_art=overtime_art;self.life_review=life_review
        self.auth_hash=hashlib.sha256(('director:'+secret).encode()).digest()
        self.nonce=hmac.new(secret.encode(),('monolith:csrf:'+origin).encode(),hashlib.sha256).hexdigest()
    def authorized(self,env):
        header=env.get('HTTP_AUTHORIZATION','')
        if not header.startswith('Basic ') or len(header)>600:return False
        try:raw=base64.b64decode(header[6:],validate=True)
        except (ValueError,binascii.Error):return False
        return hmac.compare_digest(hashlib.sha256(raw).digest(),self.auth_hash)
    def __call__(self,env,start):
        security=[('Cache-Control','no-store, private'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('X-Frame-Options','DENY'),('Strict-Transport-Security','max-age=31536000'),('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://github.com https://raw.githubusercontent.com https://user-images.githubusercontent.com https://private-user-images.githubusercontent.com https://objects.githubusercontent.com; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
        def error(status,message,extra=()):
            raw=json.dumps({'error':message}).encode();start(status,[('Content-Type','application/json'),('Content-Length',str(len(raw))),*security,*extra]);return [raw]
        if env.get('HTTP_HOST')!=self.host or env.get('wsgi.url_scheme')!='https':return error('403 Forbidden','Invalid HTTPS origin')
        if not self.authorized(env):return error('401 Unauthorized','Owner authentication required',[('WWW-Authenticate','Basic realm="Monolith Studio private test", charset="UTF-8"')])
        method=env.get('REQUEST_METHOD');path=env.get('PATH_INFO','')
        if method not in ('GET','POST'):return error('405 Method Not Allowed','Method not allowed')
        # Optional, private review candidate, explicitly project-scoped and read-only.
        if path=='/life-review' or path.startswith('/life-review/'):
            if self.life_review is None:return error('404 Not Found','Review not enabled')
            if 'flyingdurian/Monolith-Studio' not in self.allowed:return error('403 Forbidden','Project not allowed')
            status,mime,raw=self.life_review.route(path,env.get('QUERY_STRING',''),method)
            start(status,[('Content-Type',mime),('Content-Length',str(len(raw))),*security])
            return [raw]
        # Isolated Overtime read-only workspace; same owner boundary, no live snapshot.
        from overtime_home import read_route
        result=read_route(path,env.get('QUERY_STRING',''),method,self.overtime_reader,self.overtime_art)
        if result is not None:
            status,mime,raw=result
            start(status,[('Content-Type',mime),('Content-Length',str(len(raw))),*security])
            return [raw]
        scopes=parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True).get('project',[])
        if len(scopes)>1 or (scopes and scopes[0] not in self.allowed):return error('403 Forbidden','Project not allowed')
        if method=='POST':
            if path not in ('/api/select','/api/action','/api/sync','/api/director-handoff') or len(scopes)!=1 or env.get('HTTP_ORIGIN')!=self.origin or not hmac.compare_digest(env.get('HTTP_X_MONOLITH_TOKEN',''),self.nonce):return error('403 Forbidden','Invalid mutation scope or CSRF token')
            # Read once, then replay exact bytes to the established API implementation.
            from io import BytesIO
            try:
                n=int(env.get('CONTENT_LENGTH') or 0)
                if not 0<n<=32000:raise ValueError()
                raw=env['wsgi.input'].read(n);a=json.loads(raw)
                if not isinstance(a,dict) or a.get('repo',scopes[0])!=scopes[0] or a.get('op')=='create_project':raise ValueError()
            except (ValueError,TypeError,KeyError):return error('400 Bad Request','Invalid scoped request')
            env=dict(env);env['wsgi.input']=BytesIO(raw)
        phase='database-connect-or-lock'
        def operation(before):
            nonlocal phase
            phase='local-engine'
            engine=CoordinationStudio(':memory:')
            try:
                phase='seed-or-restore'
                if before is None:self.seed(engine)
                else:restore_snapshot(engine,before,self.allowed)
                if {r['repo'] for r in engine.list()}!=self.allowed:raise ValueError('Unexpected test project set')
                phase='application-factory'
                app=self.make_app(engine,self.origin,self.nonce);status=[];headers=[]
                def capture(s,h):status.append(s);headers.extend(h)
                phase='request-handler'
                raw=b''.join(app(env,capture))
                if len(status)!=1:raise RuntimeError('Invalid application response')
                # Save successful writes and the explicitly retained sync-error record. Never save failed ordinary mutations.
                persist=before is None or method=='POST' and (status[0].startswith('2') or path=='/api/sync')
                phase='snapshot-export'
                after=export_snapshot(engine,self.allowed) if persist else None
                phase='database-write-or-commit'
                # Return only after the external storage transaction commits.
                return after,(status[0],headers,raw)
            finally:engine.db.close()
        try:status,headers,raw=self.store.transact(operation)
        except Exception as exc:
            # Emit only fixed categories, never raw exception text, DSN, request or data.
            import logging
            state=getattr(exc,'sqlstate',None)
            state=state if isinstance(state,str) and re.fullmatch(r'[A-Z0-9]{5}',state) else 'none'
            msg=str(exc).lower()
            category=next((label for term,label in (
                ('certificate','tls-certificate'),('sslrootcert','tls-root-config'),
                ('password authentication failed','db-authentication'),('permission denied','db-permission'),
                ('could not translate host','db-dns'),('timeout','timeout'),('connection refused','db-connection'),
                ('invalid connection option','db-option'),('no such table','local-schema'),
                ('readonly database','local-readonly'),('unable to open database','local-open')
            ) if term in msg),'unclassified')
            logging.getLogger('monolith.hosted').error('WEB-TEST-02 failure phase=%s class=%s sqlstate=%s category=%s',phase,type(exc).__name__,state,category)
            return error('503 Service Unavailable','Private test storage or runtime unavailable; no success recorded')
        keys={k.lower() for k,_ in security}
        start(status,[(k,v) for k,v in headers if k.lower() not in keys]+security);return [raw]

class ScopedGitHub:
    """Only established read endpoints for the explicitly configured repositories."""
    supports_issue_lookup=True
    PATHS={'issues?state=all&per_page=100','pulls?state=all&per_page=100','actions/runs?per_page=100','issues/comments?per_page=100'}
    def __init__(self,allowed,fetch):self.allowed=frozenset(allowed);self.fetch=fetch
    def __call__(self,repo,path):
        if repo not in self.allowed or not (path in self.PATHS or re.fullmatch(r'issues/[1-9][0-9]*',path)):raise ValueError('GitHub read outside approved scope')
        try:return self.fetch(repo,path)
        except Exception as e:raise ValueError('GitHub refresh failed; check configured read-only access and limits') from None
