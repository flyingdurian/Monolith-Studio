"""Browser scope and native pixel tests, no private or proposed art in CI."""
import json,tempfile,threading,hashlib
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from launch import create_app,bind_server
from coordination import CoordinationStudio,apply_reset
from checkpoint import upgrade
from original_checkpoint import seed_monolith,MONOLITH,PILOT
from direction_c import apply_direction_c
from studio_directory import RoomCatalog
from test_studio_directory import catalog_fixture,write_room
from test_scene import png
from studio_directory import planned
from test_review_pose import pose_fixture
from test_room_interaction import room_pose
from test_paired_pose import add_paired_pose
from scene_pack import ScenePack
from test_master02_pixels import review_fixture
from test_master02_seated import add_support_fixture
from master02 import SOURCE_SHA

BASE='http://127.0.0.1:19001'
def url(repo,room=None):return BASE+'/?'+urlencode({'project':repo,**({'room':room} if room else {})})

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);e=CoordinationStudio(root/'studio.sqlite');upgrade(e,json.loads(Path('seed.json').read_text()));seed_monolith(e);apply_reset(e);apply_direction_c(e)
        catalog_path=catalog_fixture(root/'rooms',e.get(PILOT));m=json.loads(catalog_path.read_text());folder=catalog_path.parent/'floor-1-hub';scene=json.loads((folder/'scene.json').read_text());raw=png(40,20,lambda x,y:b'\xf1\xd4\x90\xff');(folder/'sign.png').write_bytes(raw);scene['assets'].append(dict(id='sign',path='sign.png',size=[40,20],sha256=hashlib.sha256(raw).hexdigest(),filter='nearest',license='test only',provenance='synthetic sign patch'));raw=json.dumps(scene).encode();(folder/'scene.json').write_bytes(raw);m['rooms']['floor-1-hub']['scene_sha256']=hashlib.sha256(raw).hexdigest();m['rooms']['floor-1-hub']['identity']=[dict(id='studio-name',kind='project-name',target=None,rect=[80,20,40,20],style='gold',baseline=e.get(PILOT)['name'],patch='sign')]
        m['overviews']={}
        for floor in ('floor-1','floor-2'):
            plate=write_room(catalog_path.parent,PILOT,'overview-'+floor,actor=False);plate.pop('portals');rooms=[r for r in planned(e.get(PILOT))['rooms'] if r['floor']==floor];plate['regions']=[dict(room=r['id'],rect=[(i%4)*80,(i//4)*80,75,75]) for i,r in enumerate(rooms)];m['overviews'][floor]=plate
            path=catalog_path.parent/plate['directory']/'scene.json';data=json.loads(path.read_bytes());tint=41 if floor=='floor-1' else 98;raw=png(320,320,lambda x,y:bytes((x%256,y%256,tint,255)));(path.parent/'base.png').write_bytes(raw);data['assets'][0]['sha256']=hashlib.sha256(raw).hexdigest();raw=json.dumps(data).encode();path.write_bytes(raw);plate['scene_sha256']=hashlib.sha256(raw).hexdigest()
        catalog_path.write_text(json.dumps(m));room_pose(catalog_path);add_paired_pose(catalog_path,e.get(PILOT));catalog=RoomCatalog(catalog_path)
        # Monolith keeps a different independent scene/pose; no cross-project reuse.
        pose_fixture(root/'monolith');mon=ScenePack(root/'monolith')
        before={r:e.get(r) for r in (MONOLITH,PILOT)}
        with bind_server() as server:
            master_review=add_support_fixture(review_fixture(root/'master02-fixture'),root/'support-fixture');master_review.public['support']['source_sha256']=SOURCE_SHA;master_review.public['source_sha256']=SOURCE_SHA; # Synthetic fixture uses the canonical directory pin, not private pixels.
            server.set_app(create_app(e,mon,offline=True,default_project=MONOLITH,room_catalogs={PILOT:catalog},master02_review=master_review));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1400,'height':950});errors=[];assets=[];page.on('pageerror',lambda ex:errors.append(str(ex)));page.on('request',lambda r:assets.append(r.url) if '/scene-assets/' in r.url else None)
                        page.goto(url(PILOT));page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert all('/room-floor-1-hub/' in a for a in assets),assets
                        assert page.locator('#spaceCapacity').inner_text().startswith('7 configured agent roles · 3 reserved of 10');assert page.locator('#spaceDesk').is_hidden();assert page.locator('#spacePending').is_hidden()
                        pixel="Array.from(document.querySelector('#officeCanvas').getContext('2d').getImageData(5,5,1,1).data).join(',')"
                        assert page.evaluate(pixel)=='33,70,104,255';signpixel="Array.from(document.querySelector('#officeCanvas').getContext('2d').getImageData(80,20,1,1).data).join(',')";assert page.evaluate(signpixel)=='241,212,144,255';assert page.evaluate("meta.studio_directory.signage[0].asset==='sign'")
                        # Exact original patch, dynamic text replacement without moving any underlying pixels.
                        page.evaluate("MonolithScene.update(meta.scene,p,role,'normal','normal',[{...meta.studio_directory.signage[0],asset:null,text:'Other studio'}])");assert page.evaluate(signpixel)=='33,70,104,255';assert page.evaluate(pixel)=='33,70,104,255';page.evaluate("MonolithScene.update(meta.scene,p,role,'normal','normal',meta.studio_directory.signage)");assert page.evaluate(signpixel)=='241,212,144,255';assets.clear()
                        page.locator('#roomPortals [data-room-portal=office-1]').click();page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert page.evaluate(pixel)=='136,68,34,255';assert all('/room-office-1/' in a for a in assets),assets
                        assert page.evaluate("role==='lead'")
                        # Exact source crop, no upsample or invented room artwork.
                        context=page.locator('#roomContext');assert context.is_visible();assert not context.evaluate('(e)=>e.open');context.locator('summary').click();page.wait_for_function("!document.getElementById('roomContextCanvas').hidden");assert page.evaluate("(()=>{let c=document.getElementById('roomContextCanvas'),r=meta.studio_directory.overviews['floor-1'].regions.find(r=>r.room==='office-1').rect;return c.width===r[2]&&c.height===r[3]&&Array.from(c.getContext('2d').getImageData(1,1,1,1).data).join(',')===[(r[0]+1)%256,(r[1]+1)%256,41,255].join(',')})()");context.locator('summary').click()
                        # Actual native pixels of an independently authored synthetic pose in this room only.
                        canvas=page.locator('#officeCanvas');toggle=page.locator('#poseReviewToggle');assert toggle.is_visible() and toggle.is_enabled();baseline=canvas.evaluate('(c)=>c.toDataURL()');toggle.click();assert page.evaluate('MonolithScene.poseReview()');assert canvas.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(210,150,1,1).data)')==[204,17,34,255];assert canvas.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(210,175,1,1).data)')==[17,68,204,255];assert canvas.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(180,210,1,1).data)')==[136,68,34,255];toggle.click();assert canvas.evaluate('(c)=>c.toDataURL()')==baseline;toggle.click()
                        page.locator('#spaceDesk').click();assert page.locator('#desk').is_visible();assert page.locator('#roleTitle').text_content()=='Lead Developer',page.locator('#roleTitle').text_content();assert page.locator('#tasks [data-task-id]').count()>0 and all(t.startswith('ENGINE-') for t in page.locator('#tasks [data-task-id]').evaluate_all('(es)=>es.map(e=>e.dataset.taskId)'));page.locator('#backStudio').click()
                        # Inspect the actual authored desk and then the other floor, no actor movement.
                        canvas=page.locator('#officeCanvas');box=canvas.bounding_box();canvas.click(position={'x':box['width']*150/320,'y':box['height']*140/320});assert page.locator('#desk').is_visible();page.locator('#backStudio').click()
                        page.locator('#sceneDetailToggle').click();assert page.evaluate('MonolithScene.detail()');portal=page.locator('#roomPortals [data-room-portal=floor-1-hub]');portal.focus();portal.press('Enter');page.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");assert not page.evaluate('MonolithScene.detail()');assert not page.evaluate('MonolithScene.poseReview()');assert page.locator('#poseReviewToggle').is_hidden();page.locator('#spaceFloor').select_option('floor-2');page.wait_for_function("meta?.studio_directory?.current==='floor-2-hub'&&MonolithScene.ready()");assert page.evaluate(pixel)=='71,104,33,255';assert not page.evaluate('MonolithScene.detail()')
                        page.locator('#spaceRoom').select_option('office-6');page.wait_for_function("meta?.studio_directory?.current==='office-6'&&MonolithScene.ready()");assert page.evaluate(pixel)=='102,69,133,255';assert page.evaluate('Object.keys(MonolithScene.positions()).length===0');page.locator('#spaceDesk').click();assert page.evaluate("role===meta.studio_directory.rooms.find(x=>x.id==='office-6').roles[0]");page.locator('#backStudio').click()
                        # Unauthored vacant office is a text status, no fallback canvas or phantom record.
                        page.locator('#spaceRoom').select_option('office-10');page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!MonolithScene.active()");assert page.locator('#spacePending').is_visible();assert page.locator('#sceneStage').is_hidden();assert page.locator('#spaceDesk').is_hidden();assert 'Reserved vacancy' in page.locator('#spaceNotice').inner_text();page.wait_for_function("!document.getElementById('roomContextCanvas').hidden");assert context.evaluate('(e)=>e.open');assert page.evaluate("(()=>{let c=document.getElementById('roomContextCanvas'),r=meta.studio_directory.overviews['floor-2'].regions.find(r=>r.room==='office-10').rect;return c.width===r[2]&&c.height===r[3]&&Array.from(c.getContext('2d').getImageData(1,1,1,1).data).join(',')===[(r[0]+1)%256,(r[1]+1)%256,98,255].join(',')})()")
                        page.locator('#refreshView').click();page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!document.querySelector('main').inert");page.reload();page.wait_for_function("meta?.studio_directory?.current==='office-10'&&!document.querySelector('main').inert");assert page.locator('#spacePending').is_visible()
                        # Master 02 uses real backend allocation, never an eleventh specialist.
                        page.locator('#overviewToggle').click();page.locator('#managementPreviewToggle').click()
                        management=page.locator('.management-preview')
                        assert management.is_visible()
                        master=management.locator('.master02-reference')
                        page.wait_for_function("document.querySelector('.master02-base')&&!document.querySelector('.master02-base').hidden")
                        assert master.locator('.master02-base').evaluate('(i)=>[i.naturalWidth,i.naturalHeight]')==[1672,941]
                        original=master.get_by_role('button',name='Approved original',exact=True)
                        chair=master.get_by_role('button',name='Chair and neutral screens (art only)',exact=True)
                        assert original.get_attribute('aria-pressed')=='true'
                        blocked=BASE+'/master02-assets/slice-chair?'+urlencode({'project':PILOT})
                        page.route(blocked,lambda route:route.abort());chair.click()
                        page.wait_for_function("document.querySelector('.master02-reference').innerText.includes('Comparison unavailable')")
                        assert master.locator('.master02-patch').count()==0
                        page.unroute(blocked);chair.click();page.wait_for_function("document.querySelector('.master02-patch')&&!document.querySelector('.master02-patch').hidden")
                        assert chair.get_attribute('aria-pressed')=='true'
                        assert master.locator('.master02-patch').evaluate('(i)=>[i.naturalWidth,i.naturalHeight]')==[280,188]
                        native=master.locator('.master02-native canvas');assert native.is_visible()
                        assert native.evaluate('(c)=>[c.width,c.height]')==[280,188]
                        assert native.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(11,100,1,1).data)')==[220,80,20,255]
                        assert native.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(60,40,1,1).data)')==[15,25,35,255]
                        fail_layer=BASE+'/master02-assets/slice-glass?'+urlencode({'project':PILOT})
                        page.route(fail_layer,lambda route:route.abort())
                        master.get_by_role('button',name='Layered empty bay',exact=True).click()
                        page.wait_for_function("document.querySelector('.master02-reference').innerText.includes('Comparison unavailable')")
                        assert master.locator('.master02-patch').count()==0 and not native.is_visible()
                        page.unroute(fail_layer);chair.click();page.wait_for_function("document.querySelector('.master02-patch')&&!document.querySelector('.master02-patch').hidden")

                        original.click();assert master.locator('.master02-patch').count()==0
                        assert 'view=management' in page.url
                        page.reload();page.wait_for_function("managementPreview&&overviewMode&&document.querySelector('.master02-base')&&!document.querySelector('.master02-base').hidden")
                        assert master.locator('.master02-patch').count()==0

                        support=master.get_by_role('region',name='Empty workstation and screen review')
                        assert support.is_visible() and support.get_by_role('combobox').count()==0
                        support.get_by_role('button',name='Preview workstation artwork').click()
                        patch=master.locator('.master02-seated-patch');patch.wait_for(state='visible')
                        assert patch.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(21,61,1,1).data)')==[10,20,30,255]
                        support.get_by_role('button',name='Restore approved original').click()
                        assert patch.count()==0
                        assert page.request.get(BASE+'/master02-assets/seated-screen-1?'+urlencode({'project':MONOLITH})).status==404
                        assert page.request.get(BASE+'/master02-assets/seated-state-neutral?'+urlencode({'project':PILOT})).status==404
                        assert page.request.get(BASE+'/master02-assets/approved-base?'+urlencode({'project':MONOLITH})).status==404
                        assert page.request.get(BASE+'/master02-assets/approved-base').status==404
                        assert management.locator('.management-floor .management-bay').count()==10
                        assert management.locator('.management-director [data-role=lead]').count()==1
                        assert management.locator('.management-floor [data-role=lead]').count()==0
                        assert management.locator('.management-floor [data-room=lower-1]').get_by_text('Unassigned reserve',exact=False).is_visible()
                        assert management.locator('.management-floor [data-room=lower-1] button').count()==0
                        assert '7 / 10 assigned offices' in management.inner_text()
                        assert '3 vacant' in management.inner_text()
                        assert 'lift access unverified' in management.inner_text().lower()
                        assert not management.get_by_text('meeting room',exact=True).count()
                        assert page.evaluate("meta.studio_directory.master02.elevator.navigation===false")
                        management.locator('.management-director [data-role=lead]').click()
                        assert page.locator('#desk').is_visible() and page.locator('#roleTitle').text_content()=='Lead Developer'
                        page.locator('#backStudio').click()
                        page.locator('#managementPreviewToggle').click()
                        assert not management.is_visible()
                        page.locator('#overviewToggle').click()
                        # All actual roles remain discoverable, jump directly to resident office across floors.
                        page.locator('#overviewToggle').click();overview=page.locator('#studioOverview');assert overview.locator('.roster-station').count()==8;assert '2 authored room workstation reviews' in overview.inner_text();assert 'Illustrated character' in overview.locator('[data-role="lead"]').inner_text();overview.get_by_role('button',name='Inspect Lead Developer office',exact=True).click();page.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert not page.locator('#studioOverview').is_visible();page.locator('#overviewToggle').click();page.locator('#studioOverview').get_by_role('button',name='Inspect Lead Developer office',exact=True).click();assert not page.locator('#studioOverview').is_visible()
                        # Master/floor overview: all actual roles and reserved rooms visible without drill-down.
                        page.locator('#overviewToggle').click();assert overview.locator('.spatial-floor').count()==2;assert overview.locator('.floor-space').count()==17;assert overview.locator('[data-vacant=true]').count()==3;assert overview.locator('.roster-station').count()==8;assert overview.locator('.floor-map.authored').count()==2;assert overview.locator('.floor-map.schematic').count()==0;page.wait_for_function("Array.from(document.querySelectorAll('.floor-map img')).length===2&&Array.from(document.querySelectorAll('.floor-map img')).every(i=>i.complete&&i.naturalWidth===320)");assert page.evaluate("document.querySelector('[data-floor=floor-2]').getBoundingClientRect().top>=document.querySelector('[data-floor=floor-1]').getBoundingClientRect().bottom");assert overview.locator('[data-role=lead] small').is_visible();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert 'Presence' in overview.inner_text() or 'presence' in overview.inner_text();assert 'view=master' in page.url
                        # Explicit paired-art toggle; no preview by default, no partial layer on failed load.
                        assert page.locator('#overviewPosePreview').is_visible();assert overview.locator('.floor-pose-layer').count()==0
                        fail=BASE+'/scene-assets/room-overview-floor-1/overview-foreground?'+urlencode({'project':PILOT});page.route(fail,lambda route:route.abort());page.locator('#overviewPosePreview').click();page.wait_for_function("document.getElementById('studioOverview').innerText.includes('Character comparison unavailable')");assert overview.locator('.floor-pose-layer').count()==0;page.unroute(fail)
                        page.locator('#overviewPosePreview').click();page.locator('#overviewPosePreview').click();page.wait_for_function("document.querySelector('.floor-pose-preview')&&!document.querySelector('.floor-pose-preview').hidden");assert overview.locator('.floor-pose-layer').count()==2;assert overview.locator('[data-pose-asset=overview-sprite]').is_visible();assert overview.locator('[data-pose-asset=overview-foreground]').is_visible();assert page.evaluate("document.querySelector('[data-pose-asset=overview-foreground]').previousElementSibling.dataset.poseAsset==='overview-sprite'");assert 'not observed presence' in overview.inner_text();assert page.request.get(BASE+'/scene-assets/room-overview-floor-1/overview-sprite?'+urlencode({'project':MONOLITH})).status==404
                        page.locator('#overviewPosePreview').click();assert overview.locator('.floor-pose-layer').count()==0
                        page.locator('[data-floor-choice=floor-2]').click();assert overview.locator('.spatial-floor').count()==1;assert overview.locator('.roster-station').count()==2;assert 'view=floor-2' in page.url;page.reload();page.wait_for_function("overviewMode&&masterFloor==='floor-2'&&document.querySelectorAll('.spatial-floor').length===1");page.locator('[data-floor-choice=all]').click();assert overview.locator('.spatial-floor').count()==2;overview.locator('[data-space=office-1]').click();page.wait_for_function("!overviewMode&&meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert 'view=' not in page.url;assert all(page.request.get(BASE+'/scene-assets/room-overview-'+floor+'/base?'+urlencode({'project':MONOLITH})).status==404 for floor in ('floor-1','floor-2'))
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
                        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.on('pageerror',lambda ex:errors.append(str(ex)));mobile.goto(url(PILOT));mobile.wait_for_function("meta?.studio_directory?.current==='floor-1-hub'&&MonolithScene.ready()");mobile.locator('#spaceRoom').select_option('office-1');mobile.wait_for_function("meta?.studio_directory?.current==='office-1'&&MonolithScene.ready()");assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1');mobile.locator('#spaceDesk').click();assert mobile.locator('#roleTitle').is_visible();mobile.locator('#backStudio').click();mobile.locator('#overviewToggle').click();assert mobile.locator('.spatial-floor').count()==2;assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors
                    finally:browser.close()
            finally:server.shutdown();thread.join(timeout=5)
        assert {r:e.get(r) for r in (MONOLITH,PILOT)}==before;e.db.close()
    print('Room directory fixture: exact two-floor native scenes, selected textures only, reciprocal doorway and desk records, vacant/pending rooms, reload/failure recovery, isolated tabs/projects, mobile, unchanged records passed')
    print('Paired overview pose fixture: manual opt-in, atomic load failure, foreground order, scope and clean restoration passed')
    print('In-room stationary pose fixture: native pixel occlusion, exact standing restoration, reset on room switch, exact floor-context crop, no invented room artwork passed')
    print('Master and floor overview fixture: all 17 rooms/8 roles, 3 vacancies, two scoped cutaway plates, stacked layout, visible character-art evidence, exact sign patch/dynamic replacement, bookmark restore, room jump, mobile and unchanged records passed')
if __name__=='__main__':main()
