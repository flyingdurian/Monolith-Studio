"""Browser smoke with synthetic textures only; private ART-F never enters CI."""
import hashlib,json,struct,tempfile,threading,zlib
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from atelier_preview import AtelierPreview,PROJECT,LAYERS,ART_G_LAYERS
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
            # Read-only evidence inspector test: exact current-project record and absent reference.
            record_url='https://github.com/'+PROJECT+'/issues/4#issuecomment-999999991'
            missing_url='https://github.com/'+PROJECT+'/issues/4#issuecomment-999999992'
            with engine.lock,engine.db:
                project=engine.get(PROJECT);t=project['tasks'][0];test_task=t['id'];test_role=t['role'];t['refs'] += [record_url,missing_url];engine.save(project)
                record=dict(key='comment:999999991',kind='comment',url=record_url,title='Synthetic exact receipt',body='TEST ONLY: exact cached evidence',state='comment',updated='2026-12-04T00:00:00Z')
                engine.db.execute('INSERT INTO records VALUES(?,?,?)',(PROJECT,record['key'],json.dumps(record)))
            preview=AtelierPreview.__new__(AtelierPreview)
            preview.files={k:png(i) for i,k in enumerate([*LAYERS,*ART_G_LAYERS])}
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
                            assert 'release identity not verified' in page.locator('#releaseSummary').inner_text()
                            page.locator('#releaseSummary').click();assert 'no verified private package identity' in page.locator('#releaseIdentity').inner_text();page.locator('#releaseSummary').click()
                            assert page.locator('#atelierPanel').is_hidden()
                            page.locator('#overviewToggle').click()
                            overview=page.locator('#studioOverview');overview.wait_for(state='visible')
                            assert overview.locator('.roster-station').count()==3
                            card=overview.locator('[data-role="pixel-art"]')
                            assert 'Character art pending' in card.inner_text() and 'Isolated atelier proof' in card.inner_text()
                            assert '1 isolated workstation proof' in overview.inner_text() and 'physical layout unverified' in overview.inner_text()
                            page.locator('#overviewToggle').click()
                            floor_button=page.locator('#floorRoles button[data-role="pixel-art"]')
                            floor_button.press('Enter')
                            assert floor_button.evaluate('(e)=>document.activeElement===e && e.getAttribute("aria-pressed")==="true"')
                            assert page.locator('#stationName').inner_text()=='Pixel Art Director'
                            initial=page.request.get(url('/api/view')).json();before=initial['project']
                            diag=initial['readiness_diagnostics'];assert diag['project']==PROJECT
                            assert {r['task']:r['eligible'] for r in diag['rows']}=={t['id']:t['eligible'] for t in before['tasks']}
                            page.locator('#toggle').click();page.locator('#deskGuide').wait_for(state='visible')
                            assert 'Overall production order vs current specialist plan' in page.locator('[data-assignment-reconciliation]').inner_text()
                            desk_button=page.locator('#roles').get_by_role('button',name=before['roles'][test_role],exact=True)
                            desk_button.press('Enter')
                            assert desk_button.evaluate('(e)=>document.activeElement===e && e.getAttribute("aria-pressed")==="true"')
                            task=page.locator('[data-task-id="'+test_task+'"]');task.wait_for(state='visible')
                            task.locator('details[data-readiness-task]').locator('summary').click()
                            assert task.locator('details[data-readiness-task]').evaluate('(e)=>e.open')
                            task.locator('[data-evidence-url="'+record_url+'"]').click()
                            assert page.locator('#evidenceHeading').evaluate('(e)=>e===document.activeElement')
                            assert page.locator('#records article').count()==1
                            assert 'TEST ONLY: exact cached evidence' in page.locator('#records').inner_text()
                            assert page.locator('#evidenceQuery').is_disabled()
                            task.locator('[data-evidence-url="'+missing_url+'"]').click()
                            assert page.locator('#records article').count()==0 and 'not present' in page.locator('#exactEvidenceLabel').inner_text()
                            page.locator('#clearExactEvidence').click();assert page.locator('#evidenceQuery').is_enabled()
                            task.locator('[data-evidence-url="'+record_url+'"]').click()
                            # Delay a project response: old task controls and artwork must be hidden/inert.
                            held=[]
                            pilot_view=url('/api/view',PILOT)
                            page.route(pilot_view,lambda route:held.append(route))
                            page.locator('#project').select_option(PILOT)
                            page.wait_for_function("document.querySelector('main').inert && desiredRepo!==p.repo")
                            assert page.locator('main').is_hidden()
                            assert page.locator('#sync').evaluate('(e)=>e.inert')
                            assert page.locator('#refreshStatus').inner_text().startswith('Loading project')
                            page.wait_for_timeout(100)
                            assert len(held)==1,held
                            held[0].continue_();page.unroute(pilot_view)
                            page.wait_for_function("p.repo===desiredRepo && p.repo!== 'flyingdurian/Monolith-Studio' && !document.querySelector('main').inert")
                            # A failed switch restores the previously displayed project, rather than exposing a mixed view.
                            monolith_view=url('/api/view')
                            page.route(monolith_view,lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"Synthetic temporary failure"}'))
                            page.locator('#project').select_option(PROJECT)
                            page.wait_for_function("p.repo===desiredRepo && p.repo!== 'flyingdurian/Monolith-Studio' && !document.querySelector('main').inert && document.getElementById('refreshStatus').textContent.startsWith('Project switch failed')")
                            assert page.locator('#project').input_value()==PILOT
                            page.unroute(monolith_view)
                            # Two requests for the same newly selected project: a late failure must not undo the successful newer view.
                            pending=[]
                            page.route(monolith_view,lambda route:pending.append(route))
                            with page.expect_request(monolith_view):
                                page.locator('#project').select_option(PROJECT)
                            with page.expect_request(monolith_view):
                                page.locator('#refreshView').click()
                            page.wait_for_timeout(100)
                            assert len(pending)==2,pending
                            pending[1].continue_()
                            page.wait_for_function("p.repo===desiredRepo && p.repo==='flyingdurian/Monolith-Studio' && !document.querySelector('main').inert")
                            pending[0].fulfill(status=503,content_type='application/json',body='{"error":"Late superseded failure"}')
                            page.wait_for_function("loadingViews===0")
                            assert page.locator('#project').input_value()==PROJECT
                            assert page.locator('#refreshStatus').inner_text()==''
                            page.unroute(monolith_view)
                            page.locator('#project').select_option(PILOT)
                            page.wait_for_function("p.repo===desiredRepo && p.repo==='flyingdurian/stickman-vancouver' && !document.querySelector('main').inert")
                            print('Project switch audit: delayed response hides old controls, failed switch restores previous project, superseded failure ignored; keyboard role focus preserved')
                            assert page.locator('#exactEvidenceBar').is_hidden() and 'TEST ONLY: exact cached evidence' not in page.locator('#records').inner_text()
                            assert page.locator('[data-assignment-reconciliation]').count()==0
                            page.locator('#project').select_option(PROJECT);page.locator('#atelierToggle').wait_for(state='visible')
                            assert page.locator('#exactEvidenceBar').is_hidden()
                            if page.locator('#desk').is_visible():page.locator('#toggle').click()
                            print('Director desk: authoritative readiness, exact cached/missing evidence, focus, clear, project switch isolation passed')
                            # Inject one failed image, then recover using the new in-place retry control.
                            failed_layer=url('/atelier-assets/floor')
                            page.route(failed_layer,lambda route:route.abort())
                            page.locator('#atelierToggle').click()
                            page.locator('#atelierRetry').wait_for(state='visible')
                            assert page.locator('#atelierInspect').is_disabled()
                            page.unroute(failed_layer)
                            page.locator('#atelierRetry').press('Enter')
                            page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            assert page.locator('#atelierRetry').is_hidden()
                            assert page.locator('#atelierCanvas img').count()==6
                            print('Atelier load audit: transient layer failure and keyboard in-place retry passed')
                            # Explicit baseline/candidate selection with exactly two replaced layers.
                            variant=page.locator('#atelierVariant');assert variant.input_value()=='baseline'
                            baseline=page.locator('#atelierCanvas img').evaluate_all('(imgs)=>imgs.map(i=>i.src)')
                            failed_candidate=url('/atelier-assets/candidate-floor')
                            page.route(failed_candidate,lambda route:route.abort())
                            variant.select_option('candidate');page.locator('#atelierRetry').wait_for(state='visible')
                            assert page.locator('#atelierInspect').is_disabled()
                            page.unroute(failed_candidate);page.locator('#atelierRetry').press('Enter')
                            page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            candidate=page.locator('#atelierCanvas img').evaluate_all('(imgs)=>imgs.map(i=>i.src)')
                            assert len(candidate)==6 and candidate[2:]==baseline[2:] and candidate[:2]!=baseline[:2]
                            assert 'B07-r7 candidate (review only)' in page.locator('#atelierStatus').inner_text()
                            variant.select_option('baseline');page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            assert page.locator('#atelierCanvas img').evaluate_all('(imgs)=>imgs.map(i=>i.src)')==baseline
                            # Leave candidate selected and verify switch resets it later.
                            variant.select_option('candidate');page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            print('ART-G comparison: exact two substitutions, candidate retry, original restore, review-only status passed')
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
                            assert page.locator('#atelierPanel').is_hidden() and page.locator('#atelierCanvas img').count()==0 and page.locator('#atelierVariantWrap').is_hidden()
                            if page.locator('#studioOverview').is_hidden():page.locator('#overviewToggle').click()
                            page.wait_for_function("document.querySelectorAll('#studioOverview .roster-station').length===8")
                            assert '0 authored room workstation reviews' in page.locator('#studioOverview').inner_text();assert page.evaluate("!meta.atelier_preview && !Object.values(meta.studio_layout.workstation_evidence).includes('isolated-atelier-proof')")
                            assert 'Isolated atelier proof' not in page.locator('#studioOverview').inner_text()
                            page.locator('#overviewToggle').click()
                            page.locator('#project').select_option(PROJECT);page.locator('#atelierToggle').wait_for(state='visible')
                            assert page.locator('#atelierPanel').is_hidden()
                            page.set_viewport_size({'width':390,'height':844});page.locator('#atelierToggle').click();assert page.locator('#atelierVariant').input_value()=='baseline'
                            page.wait_for_function('!document.getElementById("atelierInspect").disabled')
                            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                            page.locator('#atelierInspect').click()
                            page.wait_for_function("document.getElementById('roleTitle').textContent==='Pixel Art Director' && !document.getElementById('desk').hidden",timeout=5000)
                            after=page.request.get(url('/api/view')).json()['project']
                            assert before['tasks']==after['tasks'] and before['roles']==after['roles'] and len(after['roles'])==3
                            assert not errors,errors
                            print('Synthetic atelier browser: six layers, keyboard focus, scoped bytes, project switch cleanup, mobile fit, unchanged roles/tasks, no page errors')
                            # Synthetic verified metadata exercises the alternate browser display only. Actual packaged launch is tested separately.
                            identity=dict(mode='verified-offline-package',source_revision='a'*40,manifest_sha256='b'*64,verified_files=71,source_archives=9,creative_status='review-only',production_navigation=False)
                            server.set_app(create_app(engine,offline=True,default_project=PROJECT,atelier=preview,release_identity=identity))
                            page.reload(wait_until='domcontentloaded');page.wait_for_function("document.getElementById('releaseSummary').textContent.startsWith('Verified offline package')")
                            page.locator('#releaseSummary').click();assert 'a'*40 in page.locator('#releaseIdentity').inner_text() and 'b'*64 in page.locator('#releaseIdentity').inner_text()
                            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
                            print('Release identity UI: ordinary runtime and synthetic verified metadata, expandable exact hashes, mobile fit passed')
                        finally:browser.close()
                finally:server.shutdown();thread.join(timeout=5)
        finally:engine.db.close()
if __name__=='__main__':main()
