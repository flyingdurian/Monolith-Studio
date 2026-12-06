"""Actual browser paint and hit-testing of an isolated synthetic seated pose."""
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
from test_review_pose import pose_fixture


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);pose_fixture(root/'pose');e=CoordinationStudio(root/'studio.sqlite')
        upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        before={r:e.get(r) for r in (MONOLITH,PILOT)}
        with bind_server() as server:
            server.set_app(create_app(e,ScenePack(root/'pose'),offline=True,default_project=MONOLITH));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1440,'height':950});errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
                        page.goto('http://127.0.0.1:19001/?'+urlencode({'project':MONOLITH}));page.wait_for_function('MonolithScene.ready()');canvas=page.locator('#officeCanvas');toggle=page.locator('#poseReviewToggle')
                        assert toggle.is_visible() and toggle.is_enabled();assert 'Stationary pose comparison' in page.locator('#origin').inner_text()
                        def pixel(x,y):return canvas.evaluate('(c,p)=>Array.from(c.getContext("2d").getImageData(...p,1,1).data)',[x,y])
                        def click_native(x,y):
                            box=canvas.bounding_box();page.mouse.click(box['x']+x*box['width']/1600,box['y']+y*box['height']/900)
                        base=canvas.evaluate('(c)=>c.toDataURL()');assert pixel(400,580)==[238,187,34,255];assert pixel(400,655)==[17,34,51,255];assert pixel(800,370)==[80,96,112,255]
                        toggle.focus();toggle.press('Space');assert toggle.get_attribute('aria-pressed')=='true';assert page.evaluate('MonolithScene.poseReview()')
                        assert pixel(755,370)==[0,153,0,255] # chair behind
                        assert pixel(800,370)==[204,17,34,255] # seated actor over chair
                        assert pixel(800,420)==[17,68,204,255] # furniture in front
                        assert pixel(400,580)==[68,102,119,255] and pixel(400,655)==[68,102,119,255] # standing figure and shadow gone
                        assert page.evaluate('MonolithScene.positions()["creative-director"].position')==[800,400]
                        click_native(800,420);assert page.locator('#desk').is_hidden() # occluded actor cannot be clicked through furniture
                        click_native(800,370);page.wait_for_function("role==='director'");assert page.locator('#desk').is_visible();page.locator('#backStudio').click()
                        # No automatic work-status selection. Manual refresh preserves local review choice.
                        page.locator('#refreshView').click();page.wait_for_function('MonolithScene.ready()');assert page.evaluate('MonolithScene.poseReview()')
                        toggle.click();assert not page.evaluate('MonolithScene.poseReview()');assert canvas.evaluate('(c)=>c.toDataURL()')==base
                        assert page.evaluate('MonolithScene.positions()["creative-director"].position')==[400,650]
                        toggle.click();page.locator('#project').select_option(PILOT);page.wait_for_function('p.repo=== '+json.dumps(PILOT)+' && !MonolithScene.active()');assert toggle.is_hidden()
                        page.locator('#project').select_option(MONOLITH);page.wait_for_function('MonolithScene.ready() && p.repo=== '+json.dumps(MONOLITH));assert toggle.is_visible();assert not page.evaluate('MonolithScene.poseReview()');assert canvas.evaluate('(c)=>c.toDataURL()')==base
                        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.on('pageerror',lambda ex:errors.append(str(ex)));mobile.goto('http://127.0.0.1:19001/?'+urlencode({'project':MONOLITH}));mobile.wait_for_function('MonolithScene.ready()');mobile.locator('#poseReviewToggle').click();assert mobile.evaluate('MonolithScene.poseReview()');assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
        print('Stationary pose review fixture: actual native pixels behind/in front of furniture, no click-through, standing shadow suppression, exact standing restoration, keyboard toggle, project reset/mobile and unchanged records passed')

if __name__=='__main__':main()
