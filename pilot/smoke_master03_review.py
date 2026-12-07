"""Browser exercise of versioned role-bound seated overlays using synthetic pixels."""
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
from test_master03_review import fixture

BASE='http://127.0.0.1:19001'
def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);e=CoordinationStudio(root/'studio.sqlite')
        upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        catalog=RoomCatalog(catalog_fixture(root/'rooms',e.get(PILOT)))
        before={r:e.get(r) for r in (MONOLITH,PILOT)}
        review=fixture(root/'fixture')
        with bind_server() as server:
            server.set_app(create_app(e,offline=True,default_project=MONOLITH,room_catalogs={PILOT:catalog},master02_review=review))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                        page.goto(BASE+'/?'+urlencode({'project':PILOT,'view':'management'}))
                        page.wait_for_function("meta?.studio_directory?.master02?.version==='master-03'&&document.querySelector('.master02-base')&&!document.querySelector('.master02-base').hidden")
                        panel=page.get_by_role('region',name='Combined seated-state review')
                        selector=panel.get_by_role('combobox',name='Seated artwork state')
                        patch=page.locator('.master02-seated-patch')
                        assert patch.count()==0 and selector.input_value()=='' and selector.locator('option').count()==3
                        assert panel.get_by_role('checkbox').count()==0
                        selector.select_option('neutral')
                        panel.get_by_text('Combined character and chair: neutral',exact=False).wait_for()
                        assert patch.evaluate('(c)=>[c.width,c.height]')==[260,151]
                        assert patch.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(36,29,1,1).data)')==[82,50,30,255]
                        blocked=BASE+'/master02-assets/seated-state-focused?'+urlencode({'project':PILOT})
                        page.route(blocked,lambda r:r.abort())
                        selector.select_option('focused')
                        panel.get_by_text('Workstation comparison unavailable; approved original retained.').wait_for()
                        assert patch.count()==0 and selector.input_value()==''
                        page.unroute(blocked);selector.select_option('focused')
                        panel.get_by_text('Combined character and chair: focused',exact=False).wait_for()
                        assert patch.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(36,29,1,1).data)')==[83,50,30,255]
                        panel.get_by_role('button',name='Restore approved original').click()
                        assert patch.count()==0
                        selector.select_option('neutral');panel.get_by_text('Combined character and chair: neutral',exact=False).wait_for()
                        page.reload();page.wait_for_function("document.querySelector('.master02-base')&&!document.querySelector('.master02-base').hidden")
                        assert patch.count()==0 and selector.input_value()==''
                        assert page.request.get(BASE+'/master02-assets/seated-state-focused?'+urlencode({'project':MONOLITH})).status==404
                        assert page.request.get(BASE+'/master02-assets/seated-state-blocked?'+urlencode({'project':PILOT})).status==404
                        assert page.get_by_role('navigation',name='Studio navigation').is_visible()
                        assert page.get_by_role('complementary',name='Studio status and recent activity').is_visible()
                        queue=page.get_by_role('region',name='Manual Director prompt queue')
                        queue.get_by_role('textbox',name='Director instruction').fill('Verify current evidence and report the next action.')
                        queue.locator('[data-directive-recipient=lead]').check()
                        queue.locator('[data-directive-recipient=art]').check()
                        queue.get_by_role('button',name='Prepare selected recipients').click()
                        assert queue.get_by_role('button',name='Copy prompt',exact=True).count()==2
                        assert queue.get_by_role('button',name='Record manually sent',exact=True).count()==2
                        assert 'No submissions made' in queue.inner_text()
                        assert not page.evaluate("p.director_dispatch_receipts?.length||0")
                        queue.get_by_role('textbox',name='Director instruction').fill('Changed instructions')
                        assert queue.get_by_role('button',name='Copy prompt',exact=True).count()==0
                        assert not errors,errors
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
    print('Master03: native neutral/focused pixels, atomic failed layer recovery, empty restore/reload, scoped assets and unchanged records passed')
if __name__=='__main__':main()
