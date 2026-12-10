"""Browser fixture only; no live chat or network dispatch."""
import json,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from overtime_home import seed
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/overtime':status,mime,data=200,'text/html',Path('overtime_home.html').read_bytes()
  elif self.path=='/api/overtime':status,mime,data=200,'application/json',json.dumps(seed()).encode()
  else:status,mime,data=503,'application/json',b'{}'
  self.send_response(status);self.send_header('Content-Type',mime);self.end_headers();self.wfile.write(data)
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch();ctx=browser.new_context(permissions=['clipboard-read','clipboard-write'])
  ctx.route('https://chatgpt.com/**',lambda r:r.fulfill(status=200,body='Synthetic private conversation only'))
  page=ctx.new_page();page.route('**/overtime-art/*.png',lambda r:r.fulfill(status=200,content_type='image/png',body=__import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aW2QAAAAASUVORK5CYII=')));page.goto('http://127.0.0.1:'+str(server.server_port)+'/overtime')
  expect(page.locator('.station')).to_have_count(9)
  expect(page.locator('.bay')).to_have_count(10)
  expect(page.locator('#crew img')).to_have_count(6)
  expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src','/overtime-art/art-director-ambient.png')
  expect(page.locator('#crew img[data-role=qa-simulation]')).to_have_attribute('src','/overtime-art/qa-simulation-ambient.png')
  expect(page.locator('#gestureControls button')).to_have_count(7)
  # Synthetic fixture: exact PNG hash, manual one-shot, overlapping request rejected, reduced-motion cancellation.
  page.evaluate("""async () => {const raw=Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aW2QAAAAASUVORK5CYII='),c=>c.charCodeAt(0));GESTURES['art-consider'].hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',raw))].map(b=>b.toString(16).padStart(2,'0')).join('');GESTURES['art-consider'].ms=500}""")
  page.locator('summary',has_text='Approved character gestures').click()
  page.locator('#gestureControls button').first.click()
  expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src',__import__('re').compile('^blob:'))
  assert page.evaluate("async () => {const g=gestureRun;await startGesture('qa-acknowledge');return g===gestureRun}")
  expect(page.locator('#gestureControls button').first).to_be_enabled(timeout=4000)
  expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src','/overtime-art/art-director-ambient.png')
  page.locator('#gestureControls button').first.click()
  expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src',__import__('re').compile('^blob:'))
  page.emulate_media(reduced_motion='reduce');expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src','/overtime-art/art-director.png')
  assert page.evaluate('gestureRun===null')
  page.emulate_media(reduced_motion='no-preference')
  expect(page.locator('#gestureControls button').first).to_be_enabled()
  # Explicit cancel while a request is pending must abort it and reject late completion.
  page.evaluate("""() => {window.originalFetch=window.fetch;window.pendingAborted=false;window.fetch=(url,opts)=>String(url).includes('/gesture-')?new Promise((resolve,reject)=>{opts.signal.addEventListener('abort',()=>{window.pendingAborted=true;reject(new Error('cancelled'))},{once:true})}):window.originalFetch(url,opts)}""")
  page.locator('#gestureControls button').first.click();expect(page.locator('#stopGesture')).to_be_enabled();expect(page.locator('#gestureStatus')).to_contain_text('Loading')
  page.locator('#stopGesture').click();assert page.evaluate('pendingAborted&&gestureRun===null');expect(page.locator('#gestureControls button').first).to_be_enabled();expect(page.locator('#gestureStatus')).to_contain_text('stopped')
  page.evaluate('() => {window.fetch=window.originalFetch}')
  # A wrong digest must never reach the image element, and a subsequent valid request can recover.
  page.evaluate("() => {window.oldGestureHash=GESTURES['art-consider'].hash;GESTURES['art-consider'].hash='0'.repeat(64)}")
  page.locator('#gestureControls button').first.click();expect(page.locator('#gestureStatus')).to_contain_text('unavailable');assert page.evaluate('gestureRun===null');expect(page.locator('#gestureControls button').first).to_be_enabled()
  page.evaluate("() => {GESTURES['art-consider'].hash=window.oldGestureHash}")
  page.locator('#gestureControls button').first.click();expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src',__import__('re').compile('^blob:'));page.locator('#stopGesture').click();assert page.evaluate('gestureRun===null')
  page.locator('summary',has_text='Approved character gestures').click()

  page.locator('#crewMotion').click();expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src','/overtime-art/art-director.png')
  page.locator('#crewMotion').click();page.emulate_media(reduced_motion='reduce');expect(page.locator('#crewMotion')).to_contain_text('paused · reduced motion');expect(page.locator('#crew img[data-role=art-director]')).to_have_attribute('src','/overtime-art/art-director.png');page.emulate_media(reduced_motion='no-preference')
  expect(page.locator('.bay[data-state=unknown]').first).to_be_visible()
  expect(page.locator('#hqImage')).to_have_attribute('src','/overtime-art/base.png')
  expect(page.locator('#auto')).to_have_attribute('aria-pressed','true')
  page.locator('#auto').click();page.locator('summary',has_text='All nine specialist workstations').click()
  page.get_by_text('Lead Developer coordination',exact=True).click();page.locator('#lead').click();send=page.get_by_role('button',name='Copy prompt & open private chat')
  expect(send).to_be_disabled()
  page.locator('input[type=password]').fill('https://chatgpt.com/share/11111111-1111-1111-1111-111111111111')
  page.locator('input[type=checkbox]').check();page.get_by_role('button',name='Save destination').click()
  expect(send).to_be_disabled()
  dest='https://chatgpt.com/c/11111111-1111-1111-1111-111111111111'
  page.locator('input[type=password]').fill(dest);page.get_by_role('button',name='Save destination').click();expect(send).to_be_enabled()
  # Stub browser clipboard and open only; verify exactly the correct destination and prompt.
  page.evaluate("""() => {window.trial=[];Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.trial.push(t)},configurable:true});window.open=(...a)=>window.trial.push(a)}""")
  send.click();expect(page.get_by_text('Prompt copied.',exact=False)).to_be_visible()
  trial=page.evaluate('window.trial');assert len(trial)==2 and trial[1][0]==dest and 'Overtime Restaurant' in trial[0] and 'Lead Developer' in trial[0] and 'read-only' in trial[0]
  expect(page.get_by_role('button',name='I have submitted the assignment')).to_have_count(0)
  page.locator('#close').click();page.locator('.station').nth(1).click();page.locator('input[type=password]').fill(dest);page.locator('input[type=checkbox]').check();page.get_by_role('button',name='Save destination').click();expect(send).to_be_disabled()
  page.locator('#close').click();page.locator('#refresh').click();expect(page.locator('#notice')).to_contain_text('showing last verified snapshot');expect(page.locator('.station')).to_have_count(9)
  page.locator('#sound').click();expect(page.locator('#sound')).to_have_attribute('aria-pressed','true');page.locator('#sound').click()
  # Synthetic checkpoint changes, never ChatGPT telemetry.
  page.evaluate("""() => { window.fixture=JSON.parse(JSON.stringify(model)); window.fixture.historical=false; window.fixture.commit='a'.repeat(40); window.fetch=async()=>({ok:true,json:async()=>window.fixture}); }""")
  page.locator('#refresh').click();expect(page.locator('#lastCheck')).to_contain_text('Authenticated check')
  page.evaluate("""() => { window.fixture=JSON.parse(JSON.stringify(model)); window.fixture.commit='b'.repeat(40); window.fixture.roles[1].checkpoint+='\\n```studio-dashboard-1\\n'+JSON.stringify({version:1,project:P,role:IDS[1],assignment:'fixture',updated:new Date().toISOString(),activity:'blocked',summary:'Blocked test',next:'Resolve test dependency',next_owner:'lead',blocker:'Missing test asset',decisions:[]})+'\\n```'; }""")
  page.locator('#refresh').click();expect(page.locator('#toast')).to_be_visible();expect(page.locator('#toastTitle')).to_contain_text('Art Director');expect(page.locator('#feed')).to_contain_text('Report updated');expect(page.locator('.bay[data-state=blocked]').first).to_be_visible()
  page.locator('#dismiss').click()
  page.evaluate("""() => { window.fetch=async()=>({ok:true,json:async()=>({project:P,commit:model.commit,unchanged:true})}); }""")
  page.locator('#refresh').click();expect(page.locator('#lastCheck')).to_contain_text('no new checkpoint commit');expect(page.locator('#toast')).to_be_hidden()
  # Current registry cards and local preview denial use synthetic metadata only.
  page.evaluate("""() => { window.fixture=JSON.parse(JSON.stringify(model)); window.fixture.commit='c'.repeat(40); window.fixture.status+='\\n## Phase 05F — latest'; window.fixture.assets=[{id:'sample',owner:'AD',storage:'partial-publish',kind:'candidate',approval:'review only',images:[{index:0,name:'sample.png',storage:'not-inline'}]}]; window.fetch=async()=>({ok:true,json:async()=>window.fixture}); }""")
  page.locator('#refresh').click();expect(page.locator('#phase')).to_have_text('Phase 05F');expect(page.locator('#assetCount')).to_have_text('1')
  page.locator('#assetGrid').get_by_role('button',name='Inspect delivery').click();expect(page.locator('#assetDialog')).to_be_visible()
  page.get_by_role('button',name='sample.png · not inline').click();expect(page.locator('#assetDetail')).to_contain_text('Preview bytes not available')
  page.locator('#assetClose').click();
  page.evaluate("""() => {const r=window.fixture.roles[0];r.checkpoint='# Lead Developer\\nA feature is on HOLD for review.\\n```studio-dashboard-1\\n'+JSON.stringify({version:1,project:P,role:IDS[0],assignment:'fixture-2',updated:new Date().toISOString(),activity:'working',summary:'Working on integration',next:'Continue testing',next_owner:'specialist',decisions:[{id:'sample-review',type:'art',title:'Review the sample',question:'Is this design suitable?',why:'It determines the next revision.',assets:['sample']}]})+'\\n```';window.fixture.commit='d'.repeat(40)}""")
  page.locator('#refresh').click();expect(page.locator('#decisionIntro')).to_contain_text('1 specific decision');expect(page.locator('.bay[data-state=working][data-decision=true]')).to_have_count(1);expect(page.locator('#decisionCards')).to_contain_text('Is this design suitable?')
  # Stale snapshots and expired explicit reports cannot show green even without refresh.
  page.locator('#lead').click();expect(page.locator('[data-live-heading]')).to_have_text('Recently reported working')
  page.evaluate('() => {lastLiveCheck=Date.now()-46000}');expect(page.locator('.bay[data-state=working]')).to_have_count(0,timeout=3000);expect(page.locator('[data-live-heading]')).to_have_text('Turn not observed',timeout=3000);page.locator('#close').click()
  page.evaluate('() => {lastLiveCheck=Date.now();live=false}');assert page.evaluate('stateFor(model.roles[0])')=='unknown'
  page.evaluate('() => {live=true;lastLiveCheck=Date.now()}');assert page.evaluate('stateFor(model.roles[0])')=='working'
  page.evaluate("() => {model.roles[0].checkpoint=model.roles[0].checkpoint.replace(/\"updated\":\"[^\"]+\"/, '\"updated\":\"'+new Date(Date.now()-360000).toISOString()+'\"')}");assert page.evaluate('stateFor(model.roles[0])')=='unknown'
  page.locator('#ambient').click();expect(page.locator('#scene')).to_have_class(__import__('re').compile('ambient'))
  # Inline review copy loads automatically, and native audio is available without playback autoplay.
  page.route('**/api/overtime/image?*',lambda r:r.fulfill(status=200,content_type='image/png',body=__import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aW2QAAAAASUVORK5CYII=')))
  page.evaluate("""() => {window.fixture.commit='e'.repeat(40);window.fixture.assets=[{id:'art',owner:'AD',delivered_at:'2026-12-10T12:00:00Z',images:[{index:900,name:'review.png',media:'image',storage:'archive-preview',preview_commit:'e'.repeat(40)}]},{id:'audio',owner:'AU',delivered_at:'2026-12-10T11:00:00Z',images:[{index:900,name:'cue.mp3',media:'audio',storage:'archive-preview',preview_commit:'e'.repeat(40)}]}]}""")
  page.locator('#refresh').click();expect(page.locator('#assetGrid .delivery-card').first).to_contain_text('art');expect(page.locator('#assetGrid img').first).to_be_visible();expect(page.locator('#assetGrid audio').first).to_have_attribute('preload','none');page.locator('#assetGrid .delivery-card').first.get_by_role('button',name='Inspect delivery').click();expect(page.locator('#assetDetail img')).to_be_visible();expect(page.locator('#assetDetail')).to_contain_text('Captured artwork');page.locator('#assetClose').click()
  browser.close()
finally:server.shutdown();server.server_close()
print('Overtime nine-role browser fixture: local bindings, rejection, combined handoff intent, refresh fallback, sound toggle passed')
