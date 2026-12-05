"""Browser smoke with synthetic textures only; private ART-F never enters CI."""
import hashlib,json,struct,tempfile,threading,zlib
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from atelier_preview import AtelierPreview,PROJECT,LAYERS
from launch import bind_server,create_app
from coordination import CoordinationStudio,apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith

PILOT='flyingdurian/stickman-vancouver'
BASE='http://127.0.0.1:19001'
def url(path,project=PROJECT):
    return BASE+path+'?'+urlencode({'project':project})
def png(index):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    row=b'\x00'+bytes((30+index*20,45,65,255 if index==0 else 20))*620
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',620,340,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(row*340))+chunk(b'IEND',b'')
def main():
    with tempfile.TemporaryDirectory() as tmp:
        engine=CoordinationStudio(Path(tmp)/'studio.sqlite')
        try:
            upgrade(engine,json.loads(Path(__file__).with_name('seed.json').read_text()))
            seed_monolith(engine);apply_reset(engine)
            preview=AtelierPreview.__new__(AtelierPreview)
            preview.files={k:png(i) for i,k in enumerate(LAYERS)}
            with bind_server() as server:
                server.set_app(create_app(engine,offline=True,default_project=PROJECT,atelier=preview))
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                try:
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True)
                        try:
                            page=browser.new_page(viewport={'width':1440,'height':900})
                            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                            page.goto(url('/'),wait_until='domcontentloaded')
                            page.locator('#atelierToggle').wait_for(state='visible')
                            assert page.locator('#atelierPanel').is_hidden()
                            page.locator('#overviewToggle').click()
                            overview=page.locator('#studioOverview');overview.wait_for(state='visible')
                            assert overview.locator('.roster-station').count()==3
                            card=overview.locator('[data-role="pixel-art"]')
                            assert 'Character art pending' in card.inner_text() and 'Isolated atelier proof' in card.inner_text()
                            assert '1 isolated workstation proof' in overview.inner_text() and 'physical layout unverified' in overview.inner_text()
                            page.locator('#overviewToggle').click()
                            before=page.request.get(url('/api/view')).json()['project']
                            page.locator('#atelierToggle').click()
                            page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            assert page.locator('#atelierCanvas img').count()==6
                            assert page.locator('#atelierCanvas img').evaluate_all('(imgs)=>imgs.every(i=>i.complete&&i.naturalWidth===620)')
                            for key,data in preview.files.items():
                                r=page.request.get(url('/atelier-assets/'+key));assert r.ok and hashlib.sha256(r.body()).digest()==hashlib.sha256(data).digest()
                                assert page.request.get(url('/atelier-assets/'+key,PILOT)).status==404
                            page.locator('#atelierStation').focus()
                            assert page.locator('#atelierStation').evaluate('(e)=>document.activeElement===e'), 'Native workstation button was not focusable'
                            page.locator('#atelierStation').press('Enter')
                            try:
                                page.wait_for_function("document.getElementById('roleTitle').textContent==='Pixel Art Director' && !document.getElementById('desk').hidden",timeout=5000)
                                assert page.locator('#roleTitle').evaluate('(e)=>document.activeElement===e')
                            except Exception:
                                print('Atelier keyboard diagnostic:',page.evaluate("()=>({roleTitle:document.getElementById('roleTitle').textContent,active:document.activeElement?.id,deskHidden:document.getElementById('desk').hidden,stationDisabled:document.getElementById('atelierStation').disabled,preview:meta?.atelier_preview?.role,role,desiredRepo,atelierKey,atelierReady,project:p?.repo})"),'page errors:',errors,flush=True)
                                raise
                            page.locator('#project').select_option(PILOT)
                            page.wait_for_function('document.getElementById("atelierToggle").hidden && p.repo===desiredRepo && p.repo!=="flyingdurian/Monolith-Studio"')
                            assert page.locator('#atelierPanel').is_hidden() and page.locator('#atelierCanvas img').count()==0
                            if page.locator('#studioOverview').is_hidden():page.locator('#overviewToggle').click()
                            page.wait_for_function("document.querySelectorAll('#studioOverview .roster-station').length===8")
                            assert '0 isolated workstation proofs' in page.locator('#studioOverview').inner_text()
                            assert 'Isolated atelier proof' not in page.locator('#studioOverview').inner_text()
                            page.locator('#overviewToggle').click()
                            page.locator('#project').select_option(PROJECT);page.locator('#atelierToggle').wait_for(state='visible')
                            assert page.locator('#atelierPanel').is_hidden()
                            page.set_viewport_size({'width':390,'height':844});page.locator('#atelierToggle').click()
                            page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                            page.locator('#atelierInspect').click()
                            page.wait_for_function("document.getElementById('roleTitle').textContent==='Pixel Art Director' && !document.getElementById('desk').hidden",timeout=5000)
                            after=page.request.get(url('/api/view')).json()['project']
                            assert before['tasks']==after['tasks'] and before['roles']==after['roles'] and len(after['roles'])==3
                            assert not errors,errors
                            print('Synthetic atelier browser: six layers, keyboard focus, scoped bytes, project switch cleanup, mobile fit, unchanged roles/tasks, no page errors')
                        finally:browser.close()
                finally:server.shutdown();thread.join(timeout=5)
        finally:engine.db.close()
if __name__=='__main__':main()
