"""Run Monolith locally; --install-office obtains original upstream assets for demonstration."""
import argparse, os, sys, json, subprocess, secrets, webbrowser, shutil
from pathlib import Path
from wsgiref.simple_server import make_server
from engine import Engine, github, TRANS
from checkpoint import Studio,upgrade
from polling import Poller
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer
class ThreadedServer(ThreadingMixIn, WSGIServer):
    daemon_threads=True
ROOT=Path(__file__).resolve().parent; UP=ROOT/'.star-office-ui'; PIN='f29c107e9728a72f2635f10b4e8203b29b37221d'; PORT=19001

def install():
    if not (3,10)<=sys.version_info[:2]<=(3,12):raise SystemExit("Use Python 3.12 (upstream pinned Pillow dependency).")
    UP.mkdir(exist_ok=True)
    subprocess.run(['git','-C',str(UP),'init'],check=True)
    subprocess.run(['git','-C',str(UP),'fetch','--depth=1','https://github.com/ringhyacinth/Star-Office-UI.git',PIN],check=True)
    subprocess.run(['git','-C',str(UP),'checkout','--detach',PIN],check=True)
    subprocess.run([sys.executable,'-m','pip','install','-r',str(UP/'backend/requirements.txt'),'--only-binary=:all:'],check=True)
    (ROOT/'.office-installed').write_text(PIN)

def load_office():
    if not (UP/'backend/app.py').exists():return None
    if subprocess.check_output(['git','-C',str(UP),'rev-parse','HEAD'],text=True).strip()!=PIN:raise RuntimeError('Unexpected upstream revision')
    if not (UP/'state.json').exists():shutil.copyfile(UP/'state.sample.json',UP/'state.json')
    os.environ.update(FLASK_SECRET_KEY=secrets.token_hex(32),ASSET_DRAWER_PASS=secrets.token_hex(24),AUTO_ROTATE_HOME_ON_PAGE_OPEN='0',OPENCLAW_WORKSPACE=str(ROOT/'local-data'/'empty-workspace'))
    sys.path.insert(0,str(UP/'backend'));from app import app
    return app

def create_app(engine,office=None,fetch=github,poller=None):
    active=engine.list()[0]['repo'];nonce=secrets.token_urlsafe(24)
    def app(env,start):
        nonlocal active
        path=env.get('PATH_INFO','');method=env['REQUEST_METHOD'];host=env.get('HTTP_HOST','')
        def response(data,status='200 OK',mime='application/json'):
            if not isinstance(data,bytes):data=json.dumps(data).encode()
            start(status,[('Content-Type',mime),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer')]);return [data]
        if host not in (f'localhost:{PORT}',f'127.0.0.1:{PORT}'):return response({'error':'Invalid host'},'403 Forbidden')
        try:
            if method=='POST':
                if not path.startswith('/api/') or env.get('HTTP_ORIGIN') not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}') or env.get('HTTP_X_MONOLITH_TOKEN')!=nonce:return response({'error':'Forbidden'},'403 Forbidden')
                n=int(env.get('CONTENT_LENGTH') or 0)
                if n<=0 or n>32000:raise ValueError('Invalid request size')
                a=json.loads(env['wsgi.input'].read(n));repo=a.get('repo',active)
                if path=='/api/action':engine.action(repo,a);active=repo
                elif path=='/api/sync':
                    if poller:
                        if not poller.run_once(repo,force=True):raise ValueError('GitHub rate limit cooldown; cached snapshot retained')
                    else:engine.sync(repo,fetch)
                elif path=='/api/select':engine.get(repo);active=repo
                else:return response({'error':'Not found'},'404 Not Found')
                return response(engine.view(active))
            if method!='GET':return response({'error':'Read only'},'405 Method Not Allowed')
            if path=='/':return response((ROOT/'index.html').read_bytes(),'200 OK','text/html; charset=utf-8')
            if path=='/api/view':return response(dict(project=engine.view(active),projects=engine.list(),token=nonce,office=office is not None,transitions={k:sorted(v) for k,v in TRANS.items()}))
            if path=='/agents':return response(engine.projection(active))
            if path=='/status':
                a=engine.projection(active);x=a[0] if a else {};return response(dict(state=x.get('state','idle'),detail='RECORDED: '+x.get('detail','Unknown'),officeName='Monolith Studio'))
            if path=='/office':
                if not office:return response(b'<html><body style="background:#171c1a;color:#eee;font:18px system-ui;padding:30px">Original Star Office UI not installed. Run install-office launcher. No substitute artwork is used.</body></html>','200 OK','text/html; charset=utf-8')
                # Serve the pinned upstream scene, changing only the guest bubble text source and main ambient bubble text.
                s=(UP/'frontend/index.html').read_text(encoding='utf-8').replace('{{VERSION_TIMESTAMP}}',PIN[:10]);old='const text = (demoVisitor && demoVisitor.bubbleText) ? demoVisitor.bubbleText : thoughts[Math.floor(Math.random() * thoughts.length)];'
                if old not in s:raise RuntimeError('Upstream guest bubble hook changed')
                s=s.replace(old,"const text = (guestAgents.find(a => a.agentId === id) || {}).detail || 'No recorded activity';")
                old2='const text = texts[Math.floor(Math.random() * texts.length)];'
                # Restrict patch to main showBubble function (ambient messages must not claim work).
                i=s.find('function showBubble()');j=s.find(old2,i)
                if i<0 or j<0:raise RuntimeError('Main bubble hook changed')
                s=s[:j]+"const text = 'Recorded work-order state; see task desk';"+s[j+len(old2):]
                # Native desktop viewport is fixed 1280 wide; parent gives it a scaled 1280x900 viewport.
                s=s.replace('</head>','<style>html,body{overflow-x:hidden!important}</style></head>',1)
                return response(s.encode(),'200 OK','text/html; charset=utf-8')
            if office and (path.startswith('/static/') or path in ['/assets/positions','/assets/defaults','/assets/auth/status','/health']):return office(env,start)
            if path=='/yesterday-memo':return response({'success':False,'memo':''})
            return response({'error':'Not found'},'404 Not Found')
        except Exception as e:return response({'error':str(e)[:400]},'400 Bad Request')
    return app

def main():
    a=argparse.ArgumentParser();a.add_argument('--install-office',action='store_true');a.add_argument('--desk-only',action='store_true');a.add_argument('--no-browser',action='store_true');args=a.parse_args()
    if args.install_office:install()
    data=ROOT/'local-data';data.mkdir(exist_ok=True);engine=Studio(data/'studio.sqlite');upgrade(engine,json.loads((ROOT/'seed.json').read_text()));poller=Poller(engine,github)
    office=None if args.desk_only else load_office();app=create_app(engine,office,poller=poller);poller.start()
    if not office:print('Desk-only mode: install original Star Office UI with --install-office.')
    url=f'http://127.0.0.1:{PORT}';print(url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    with make_server('127.0.0.1',PORT,app,server_class=ThreadedServer) as srv:srv.serve_forever()
if __name__=='__main__':main()
