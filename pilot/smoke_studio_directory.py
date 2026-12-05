"""Browser scope and native pixel tests, no private or proposed art in CI."""
import json,tempfile,threading
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from launch import create_app,bind_server
from coordination import CoordinationStudio,apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith,MONOLITH,PILOT
from direction_c import apply_direction_c
from studio_directory import RoomCatalog
from test_studio_directory import catalog_fixture
from test_review_pose import pose_fixture
from scene_pack import ScenePack

BASE='http://127.0.0.1:19001'
def url(repo,room=None):return BASE+'/?'+urlencode({'project':repo,**({'room':room} if room else {})})

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);e=CoordinationStudio(root/'studio.sqlite');upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        catalog=RoomCatalog(catalog_fixture(root/'rooms',e.get(PILOT)))
        # Monolith keeps a different independent scene/pose; no cross-project reuse.
        pose_fixture(root/'monolith');mon=ScenePack(root/'monolith')
        before={r:e.get(r) for r in (MONOLITH,PILOT)}
        with bind_server() as server:
            server.set_app(create_app(e,mon,offline=True,default_project=MONOLITH,room_catalogs={PILOT:catalog}));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1400,'height':950});errors=[];assets=[];page.on('pageerror',lambda ex:errors.append(str(ex)));page.on('request',lambda r:assets.append(r.url) if '/scene-assets/' in r.url else None)
                        page.goto(url(PILOT));page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert all('/room-floor-1-hub/' in a for a in assets),assets
                        assert page.locator('#spaceCapacity').inner_text().startswith('7 configured agent roles · 3 reserved of 10');assert page.locator('#spaceDesk').is_hidden();assert page.locator('#spacePending').is_hidden()
                        pixel="Array.from(document.querySelector('#officeCanvas').getContext('2d').getImageData(5,5,1,1).data).join(',')"
                        assert page.evaluate(pixel)=='33,70,104,255';assets.clear()
                        page.locator('#roomPortals [data-room-portal=office-1]').click();page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert page.evaluate(pixel)=='136,68,34,255';assert all('/room-office-1/' in a for a in assets),assets
                        assert page.evaluate("role==='lead'");page.locator('#spaceDesk').click();assert page.locator('#desk').is_visible();assert page.locator('#roleTitle').text_content()=='Lead Developer',page.locator('#roleTitle').text_content();assert page.locator('#tasks [data-task-id]').count()>0 and all(t.startswith('ENGINE-') for t in page.locator('#tasks [data-task-id]').evaluate_all('(es)=>es.map(e=>e.dataset.taskId)'));page.locator('#backStudio').click()
                        # Inspect the actual authored desk and then the other floor, no actor movement.
                        canvas=page.locator('#officeCanvas');box=canvas.bounding_box();canvas.click(position={'x':box['width']*150/320,'y':box['height']*140/320});assert page.locator('#desk').is_visible();page.locator('#backStudio').click()
                        page.locator('#sceneDetailToggle').click();assert page.evaluate('MonolithScene.detail()');portal=page.locator('#roomPortals [data-room-portal=floor-1-hub]');portal.focus();portal.press('Enter');page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert not page.evaluate('MonolithScene.detail()');page.locator('#spaceFloor').select_option('floor-2');page.wait_for_function("meta?.studio_directory?.current==='floor-2-hub'&&MonolithScene.ready()");assert page.evaluate(pixel)=='71,104,33,255';assert not page.evaluate('MonolithScene.detail()')
                        page.locator('#spaceRoom').select_option('office-6');page.wait_for_function("meta?.studio_directory?.current==='office-6'&&MonolithScene.ready()");assert page.evaluate(pixel)=='102,69,133,255';assert page.evaluate('Object.keys(MonolithScene.positions()).length===0');page.locator('#spaceDesk').click();assert page.evaluate("role===meta.studio_directory.rooms.find(x=>x.id==='office-6').roles[0]");page.locator('#backStudio').click()
                        # Unauthored vacant office is a text status, no fallback canvas or phantom record.
                        page.locator('#spaceRoom').select_option('office-10');page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!MonolithScene.active()");assert page.locator('#spacePending').is_visible();assert page.locator('#sceneStage').is_hidden();assert page.locator('#spaceDesk').is_hidden();assert 'Reserved vacancy' in page.locator('#spaceNotice').inner_text()
                        page.locator('#refreshView').click();page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!document.querySelector('main').inert");page.reload();page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!document.querySelector('main').inert");assert page.locator('#spacePending').is_visible()
                        # All actual roles remain discoverable, jump directly to resident office across floors.
                        page.locator('#overviewToggle').click();overview=page.locator('#studioOverview');assert overview.locator('.roster-station').count()==8;assert '2 authored room workstation reviews' in overview.inner_text();assert 'Illustrated character' in overview.locator('[data-role="lead"]').inner_text();overview.get_by_role('button',name='Inspect Lead Developer office',exact=True).click();page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert not page.locator('#studioOverview').is_visible();page.locator('#overviewToggle').click();page.locator('#studioOverview').get_by_role('button',name='Inspect Lead Developer office',exact=True).click();assert not page.locator('#studioOverview').is_visible()
                        # Fail a room response after a delay: previous scene hidden until response,
                        # then exact prior room restored. Browser should not expose previous controls.
                        held=[];room_url=BASE+'/api/view?'+urlencode({'room':'office-2','project':PILOT})
                        page.route(room_url,lambda route:held.append(route));page.locator('#spaceRoom').select_option('office-2');page.wait_for_function("document.querySelector('main').inert&&desiredRoom==='office-2'");page.wait_for_timeout(120);assert len(held)==1,held;assert page.locator('main').is_hidden()
                        held[0].fulfill(status=503,content_type='application/json',body='{"error":"injected room failure"}');page.wait_for_function("document.getElementById('refreshStatus').textContent.includes('Room switch failed')");assert page.evaluate("meta.studio_directory.current==='office-1'&&desiredRoom==='office-1'");assert not page.locator('main').evaluate('(e)=>e.inert')
                        held.clear();page.locator('#spaceRoom').select_option('office-2');page.wait_for_function("document.querySelector('main').inert&&desiredRoom==='office-2'");page.locator('#refreshView').click();page.wait_for_timeout(120);assert len(held)==2,held
                        held[1].continue_();page.wait_for_function("meta.studio_directory.current==='office-2'&&!document.querySelector('main').inert");held[0].fulfill(status=503,content_type='application/json',body='{"error":"late superseded room failure"}');page.wait_for_function('loadingViews===0');assert page.evaluate("desiredRoom==='office-2'&&meta.studio_directory.current==='office-2'");assert not page.locator('#refreshStatus').inner_text();page.unroute(room_url)
                        page.locator('#spaceRoom').select_option('office-1');page.wait_for_function("meta.studio_directory.current==='office-1'&&MonolithScene.ready()")
                        # Per-tab room selection, exact scope and reset on project switch.
                        other=browser.new_page(viewport={'width':1000,'height':900});other.goto(url(PILOT,'floor-2-hub'));other.wait_for_function("meta?.studio_directory?.current==='floor-2-hub'&&MonolithScene.ready()");assert page.evaluate("meta.studio_directory.current==='office-1'");assert other.evaluate("meta.studio_directory.current==='floor-2-hub'")
                        page.locator('#project').select_option(MONOLITH);page.wait_for_function('p.repo==='+json.dumps(MONOLITH)+'&&MonolithScene.ready()');assert page.locator('#spaceDirectory').is_hidden();assert page.locator('#poseReviewToggle').is_visible();assert page.request.get(BASE+'/scene-assets/room-office-1/base?'+urlencode({'project':MONOLITH})).status==404
                        page.locator('#project').select_option(PILOT);page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert other.evaluate("meta.studio_directory.current==='floor-2-hub'")
                        # Invalid bookmarked room recovers to scoped project entry.
                        invalid=browser.new_page();invalid.goto(url(PILOT,'not-a-room'));invalid.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert 'Requested room unavailable' in invalid.locator('#refreshStatus').inner_text()
                        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.on('pageerror',lambda ex:errors.append(str(ex)));mobile.goto(url(PILOT));mobile.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");mobile.locator('#spaceRoom').select_option('office-1');mobile.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1');mobile.locator('#spaceDesk').click();assert mobile.locator('#roleTitle').is_visible();assert not errors,errors
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
    print('Room directory fixture: exact two-floor native scenes, selected textures only, reciprocal doorway and desk records, vacant/pending rooms, reload/failure recovery, isolated tabs/projects, mobile, unchanged records passed')
if __name__=='__main__':main()
