"""Real Chromium import fixture: generated synthetic images only."""
import tempfile,threading,json,base64
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from life_owner_review import OwnerReview,Q
from life_review import MANIFEST_PIN
from life_review_fixture import synthetic
from test_life_owner_review import SECRET
with tempfile.TemporaryDirectory() as d:
    root=Path(d);pin=synthetic(root)
    data=json.dumps(dict(schema='monolith-life-owner-bundle-1',assets={f.name:base64.b64encode(f.read_bytes()).decode() for f in root.iterdir()})).encode()
    app=OwnerReview('https://review.test',SECRET);fixture={'synthetic':False}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            u=urlsplit(self.path);env=dict(HTTP_HOST='review.test',PATH_INFO=u.path,REQUEST_METHOD='GET',QUERY_STRING=u.query,HTTP_AUTHORIZATION=self.headers.get('Authorization',''),**{'wsgi.url_scheme':'https'})
            out=[];raw=b''.join(app(env,lambda s,h:out.append((s,h))))
            if fixture['synthetic'] and u.path=='/life-review/import.js' and out[0][0]=='200 OK':
                # Explicit test-only substitution, never in deployed source.
                assert raw.count(MANIFEST_PIN.encode())==1;raw=raw.replace(MANIFEST_PIN.encode(),pin.encode())
            self.send_response(int(out[0][0].split()[0]))
            for k,v in out[0][1]:
                self.send_header(k,str(len(raw)) if k.lower()=='content-length' else v)
            self.end_headers();self.wfile.write(raw)
        def log_message(self,*a):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=p.chromium.launch();ctx=b.new_context(http_credentials={'username':'director','password':SECRET})
            page=ctx.new_page();requests=[];page.on('request',lambda r:requests.append(r.url));url='http://127.0.0.1:'+str(server.server_port)+'/'
            page.goto(url);expect(page.locator('#scene')).to_be_hidden();expect(page.locator('#sound')).to_be_disabled()
            def choose(raw):page.locator('#bundle').set_input_files({'name':'private-fixture.json','mimeType':'application/json','buffer':raw})
            choose(data);expect(page.locator('#bundleStatus')).to_contain_text('Bundle rejected');expect(page.locator('#bundle')).to_be_enabled()
            fixture['synthetic']=True;page.reload()
            bad=json.loads(data);bad['assets']['lead.png']=base64.b64encode(b'not an image').decode();choose(json.dumps(bad).encode());expect(page.locator('#bundleStatus')).to_contain_text('Bundle rejected')
            choose(data);expect(page.locator('#bundleStatus')).to_contain_text('Verified private LIFE-02 bundle loaded');expect(page.locator('#motion')).to_be_enabled();expect(page.locator('#scene')).to_be_visible()
            assert page.evaluate("['base','director','lead','art'].every(id=>document.getElementById(id).naturalWidth>0)")
            expect(page.locator('#bundle')).to_be_disabled()
            assert not any('/life-review/manifest.json' in v or '.png?' in v for v in requests),requests
            page.locator('#motion').click();expect(page.locator('#motion')).to_have_attribute('aria-pressed','true')
            page.locator('#weather').click();expect(page.locator('.rain.left')).to_be_visible()
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.reload();expect(page.locator('#scene')).to_be_hidden();expect(page.locator('#bundle')).to_be_enabled();expect(page.locator('#sound')).to_be_disabled()
            b.close()
    finally:
        server.shutdown();server.server_close()
print('LIFE owner import synthetic Chromium: default pin rejection, corrupt asset denial, exact local load, no asset network requests, motion, mobile and reload clearing passed')
