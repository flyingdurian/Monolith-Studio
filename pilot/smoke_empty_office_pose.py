"""Browser proof: one stationary sprite, no fake standing/default occupant."""
import json,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from launch import create_app,bind_server
from coordination import CoordinationStudio,apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith,MONOLITH,PILOT
from direction_c import apply_direction_c
from studio_directory import RoomCatalog
from test_studio_directory import catalog_fixture
from test_room_interaction import room_pose
from test_empty_office_pose import empty_pose
from urllib.parse import urlencode
BASE='http://127.0.0.1:19001'
def url(repo,room=None):return BASE+'/?'+urlencode({'project':repo,**({'room':room} if room else {})})
def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);e=CoordinationStudio(root/'studio.sqlite');upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        p=catalog_fixture(root/'rooms',e.get(PILOT));room_pose(p);empty_pose(p);c=RoomCatalog(p);before={r:e.get(r) for r in (MONOLITH,PILOT)}
        with bind_server() as server:
            server.set_app(create_app(e,offline=True,default_project=PILOT,room_catalogs={PILOT:c}));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1280,'height':900});page.goto(url(PILOT,'office-1'));page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()")
                        canvas=page.locator('#officeCanvas');toggle=page.locator('#poseReviewToggle');assert toggle.inner_text()=='Preview seated character (art only)';baseline=canvas.evaluate('(c)=>c.toDataURL()')
                        px=lambda x,y:canvas.evaluate('(c,p)=>Array.from(c.getContext("2d").getImageData(...p,1,1).data)',[x,y])
                        assert px(210,150)==[136,68,34,255];assert not page.evaluate('MonolithScene.poseReview()');assert page.evaluate('Object.keys(MonolithScene.positions()).length===0')
                        toggle.click();assert toggle.inner_text()=='Restore empty office';assert px(210,150)==[204,17,34,255];assert px(210,175)==[17,68,204,255]
                        toggle.click();assert canvas.evaluate('(c)=>c.toDataURL()')==baseline;assert page.evaluate('Object.keys(MonolithScene.positions()).length===0')
                        toggle.click();page.locator('#spaceRoom').select_option('floor-1-hub');page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()")
                        page.locator('#spaceRoom').select_option('office-1');page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()")
                        assert not page.evaluate('MonolithScene.poseReview()');assert canvas.evaluate('(c)=>c.toDataURL()')==baseline
                        assert page.request.get(BASE+'/scene-assets/room-office-1/seated?'+urlencode({'project':MONOLITH})).status==404
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
    print('Empty office pose fixture: no default occupant, exact native seated/occluder pixels, exact empty restoration, scope and room switch passed')
if __name__=='__main__':main()
