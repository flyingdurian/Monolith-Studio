"""Real Chromium UI and WebAudio control checks against synthetic art; no listening claim."""
import tempfile,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit
from unittest.mock import patch
from playwright.sync_api import sync_playwright,expect
from hosted_runtime import HostedApplication
from life_review import LifeReview,PROJECT
from life_review_fixture import synthetic
from test_life_review import SECRET,NoStore,Q
with tempfile.TemporaryDirectory() as root:
    pin=synthetic(root)
    with patch('life_review.MANIFEST_PIN',pin):review=LifeReview(root)
    app=HostedApplication('https://review.test',SECRET,[PROJECT],NoStore(),None,None,life_review=review)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            u=urlsplit(self.path)
            if u.path=='/':
                self.send_response(200);self.end_headers();self.wfile.write(b'Synthetic headquarters return');return
            env=dict(HTTP_HOST='review.test',PATH_INFO=u.path,REQUEST_METHOD='GET',QUERY_STRING=u.query,HTTP_AUTHORIZATION=self.headers.get('Authorization',''),**{'wsgi.url_scheme':'https'})
            out=[];data=b''.join(app(env,lambda s,h:out.append((s,h))))
            self.send_response(int(out[0][0].split()[0]))
            for k,v in out[0][1]:self.send_header(k,v)
            self.end_headers();self.wfile.write(data)
        def log_message(self,*a):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=p.chromium.launch()
            context=b.new_context(http_credentials={'username':'director','password':SECRET},viewport={'width':1440,'height':900})
            page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            url='http://127.0.0.1:'+str(server.server_port)+'/life-review?'+Q
            page.goto(url);expect(page.locator('#motion')).to_be_enabled()
            assert page.evaluate("['base','lead','director','art'].every(id=>document.getElementById(id).naturalWidth>0)")
            assert page.evaluate('ctx===null && !blink && !weather')
            page.locator('#motion').click();expect(page.locator('#motion')).to_have_attribute('aria-pressed','true')
            t=page.evaluate('timer');page.locator('#weather').click();assert page.evaluate('timer')==t
            expect(page.locator('.rain.left')).to_be_visible()
            page.emulate_media(reduced_motion='reduce')
            expect(page.locator('#motion')).to_contain_text('paused');expect(page.locator('.rain.left')).to_be_hidden()
            page.locator('#motion').click();expect(page.locator('#motion')).to_be_disabled()
            page.emulate_media(reduced_motion='no-preference');expect(page.locator('#motion')).to_be_enabled()
            expect(page.locator('#motion')).to_have_attribute('aria-pressed','false')
            # Observe the real DOM change without unsafe-eval or weakening CSP.
            page.evaluate("""() => {const art=document.getElementById('art'),open=art.src;const observer=new MutationObserver(()=>{if(art.src!==open){art.dataset.ciBlinkObserved='yes';observer.disconnect()}});observer.observe(art,{attributes:true,attributeFilter:['src']})}""")
            page.locator('#motion').click()
            expect(page.locator('#art')).to_have_attribute('data-ci-blink-observed','yes',timeout=5500)
            page.locator('#motion').click()
            page.locator('#deliveryCue').click();expect(page.locator('#message')).to_contain_text('Enable Sound')
            page.locator('#sound').click();expect(page.locator('#sound')).to_have_attribute('aria-pressed','true',timeout=10000)
            assert page.evaluate("ctx.state==='running'")
            page.locator('#deliveryCue').click();expect(page.locator('#message')).to_contain_text('not a specialist event')
            page.locator('#musicVol').fill('0')
            assert page.evaluate("JSON.parse(localStorage.getItem(key))[0]===0")
            page.locator('#sound').click();expect(page.locator('#sound')).to_have_attribute('aria-pressed','false')
            assert page.evaluate("ctx.state==='suspended' && !enabled")
            page.reload();expect(page.locator('#motion')).to_be_enabled();expect(page.locator('#musicVol')).to_have_value('0')
            expect(page.locator('#sound')).to_have_attribute('aria-pressed','false')
            page.set_viewport_size({'width':390,'height':844})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert not errors,errors
            page.route('**/life-review/lead.png?*',lambda r:r.fulfill(status=404,body='missing'))
            page.reload();expect(page.locator('#failure')).to_contain_text('unavailable');expect(page.locator('#motion')).to_be_disabled()
            b.close()
    finally:
        server.shutdown();server.server_close()
print('LIFE synthetic Chromium: protected assets, motion, reduced motion, WebAudio state, mute, persistence, mobile fit and failed asset passed; no artwork or audible quality claim')
