"""Relocated full-frame synthetic workstation layout; never sends private art to CI."""
import json,tempfile,threading
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from launch import bind_server,create_app
from coordination import CoordinationStudio,apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith,MONOLITH,PILOT
from direction_c import apply_direction_c
from scene_pack import ScenePack
from test_review_workstations import layout_fixture


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);m=layout_fixture(root/'layout');e=CoordinationStudio(root/'studio.sqlite')
        upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        before={r:e.get(r) for r in (MONOLITH,PILOT)}
        with bind_server() as server:
            server.set_app(create_app(e,ScenePack(root/'layout'),offline=True,default_project=MONOLITH));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1440,'height':950});errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
                        page.goto('http://127.0.0.1:19001/?'+urlencode({'project':MONOLITH}));page.wait_for_function('MonolithScene.ready()');canvas=page.locator('#officeCanvas')
                        assert 'Integrated layout diagnostic' in page.locator('#origin').inner_text();assert page.locator('#atelierToggle').is_hidden()
                        assert page.evaluate("[document.getElementById('officeCanvas').width,document.getElementById('officeCanvas').height]")==[1920,1080]
                        assert page.evaluate('Object.keys(MonolithScene.positions()).sort()')==['creative-director','kapi','lead-developer']
                        def click_native(x,y):
                            box=canvas.bounding_box();page.mouse.click(box['x']+x*box['width']/1920,box['y']+y*box['height']/1080)
                        def role_is(role):
                            page.wait_for_function('role=== '+json.dumps(role));assert page.locator('#desk').is_visible()
                        # Entirely relocated desks, not original HQ coordinates or actor bounds.
                        click_native(1450,240);role_is('director');page.locator('#backStudio').click()
                        click_native(230,400);role_is('lead');page.locator('#backStudio').click()
                        click_native(1500,875);role_is('pixel-art');assert page.locator('#rolePortrait').is_hidden();assert page.evaluate('MonolithScene.selectedActor()') is None;page.locator('#backStudio').click()
                        canvas.focus();canvas.press('ArrowLeft');role_is('lead');page.locator('#backStudio').click();canvas.focus();canvas.press('ArrowRight');role_is('pixel-art');page.locator('#backStudio').click()
                        canvas.focus();canvas.press('ArrowRight');page.locator('#characterInfo').wait_for(state='visible');assert page.locator('#characterName').inner_text()=='Companion fixture';page.locator('#characterClose').click()
                        # Native-detail click after real scrolling; no world-coordinate change.
                        page.locator('#sceneDetailToggle').click();page.wait_for_function('MonolithScene.detail()');stage=page.locator('#sceneStage');stage.evaluate('(e)=>{e.scrollLeft=e.scrollWidth;e.scrollTop=e.scrollHeight}')
                        click_native(1500,875);role_is('pixel-art');page.locator('#backStudio').click();page.locator('#sceneDetailToggle').click()
                        page.locator('#overviewToggle').click();overview=page.locator('#studioOverview');assert overview.locator('.roster-station').count()==3;assert '3 integrated workstation review points' in overview.inner_text();assert 'Character art pending' in overview.locator('[data-role="pixel-art"]').inner_text();assert 'Integrated workstation review' in overview.locator('[data-role="pixel-art"]').inner_text();page.locator('#overviewToggle').click()
                        # Native scene has not gained an actor or any movement.
                        assert page.evaluate('Object.fromEntries(Object.entries(MonolithScene.positions()).map(([k,v])=>[k,v.position]))')=={'creative-director':[1500,490],'lead-developer':[260,690],'kapi':[900,620]}
                        page.locator('#project').select_option(PILOT);page.wait_for_function('p.repo=== '+json.dumps(PILOT)+' && !MonolithScene.active()');assert 'Integrated layout diagnostic' not in page.locator('#origin').inner_text()
                        page.locator('#project').select_option(MONOLITH);page.wait_for_function('MonolithScene.ready() && p.repo=== '+json.dumps(MONOLITH));assert not page.evaluate('MonolithScene.detail()')
                        assert not errors,errors
                        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.on('pageerror',lambda ex:errors.append(str(ex)));mobile.goto('http://127.0.0.1:19001/?'+urlencode({'project':MONOLITH}));mobile.wait_for_function('MonolithScene.ready()');assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1');mobile.locator('#overviewToggle').click();mobile.locator('#studioOverview [data-role="pixel-art"]').click();mobile.locator('#roleTitle').wait_for(state='visible');assert mobile.evaluate("role==='pixel-art'");assert not errors,errors
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
        print('Integrated workstation fixture: relocated three desks, two humans + independent companion, click/keyboard/native scroll/mobile, offline scope, static positions and unchanged task records passed')

if __name__=='__main__':main()
