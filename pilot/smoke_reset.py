"""Actual loopback/Chromium smoke; no writes to GitHub, no creative review artifacts."""
import asyncio,json
from urllib.parse import urlencode
from pathlib import Path
from playwright.async_api import async_playwright

BASE='http://127.0.0.1:19001';PILOT='flyingdurian/stickman-vancouver';MON='flyingdurian/Monolith-Studio'
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True);ctx=await b.new_context(viewport={'width':1600,'height':1000});page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:(errors.append(str(e)),print('PAGE ERROR:',str(e),flush=True)))
  await page.goto(BASE,wait_until='domcontentloaded');await page.locator('#project option').first.wait_for(state='attached');await page.locator('#project').select_option(PILOT);await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')");await page.get_by_role('button',name='Open task desk',exact=True).click()
  def scoped(path,repo):return BASE+path+'?'+urlencode({'project':repo})
  async def view():return await (await page.request.get(scoped('/api/view',await page.locator('#project').input_value()))).json()
  reg=await (await page.request.get(scoped('/api/art-registry',await page.locator('#project').input_value()))).json();assert reg['project']==PILOT and reg['batches']==[] and reg['saved_review_selection']==[]
  v=await view();p0=v['project'];assert p0['repo']==PILOT;assert all(not t['eligible'] for t in p0['tasks'] if t.get('candidate_dependency'));assert next(c for c in p0['candidate_history'] if c['candidate']['version']=='Rainline Yard 01')['qa_reviewed'];assert not next(t for t in p0['tasks'] if t['id']=='ART-005')['eligible']
  ready=next((t for t in p0['tasks'] if t['id']=='ENGINE-011' and t['eligible']),None)
  if ready:
   await page.locator('#floorRoles').get_by_role('button',name='Lead Developer',exact=True).click();await page.get_by_role('button',name='Prepare prompt',exact=True).first.click();assert 'ENGINE-011' in await page.locator('#tasks pre').inner_text();print('Current Lead activation prompt prepared (not submitted)',flush=True)
  # Real read-only GitHub sync: exact new issue IDs must appear in records.
  for i in range(120):
   v=await view();p0=v['project']
   if p0.get('sync') and all(any(r['key']=='issue:'+str(n) for r in p0['records']) for n in [60,61,62,63]):break
   await asyncio.sleep(1)
  else:raise AssertionError('Actual pilot sync incomplete: '+str({k:p0.get(k) for k in ('sync','sync_phase','sync_error','sync_attempt','sync_diagnostics')})+' issue keys='+str([x['key'] for x in p0['records'] if x['kind']=='issue']))
  # Evidence paging and focus preservation on an actual synchronized repository.
  await page.evaluate('load()')
  assert await page.locator('#records article').count()<=25
  await page.locator('#evidenceQuery').fill('issue:60');await page.locator('#evidenceKind').select_option('issue')
  assert await page.locator('#records article').count()==1
  assert 'issue:60' in await page.locator('#records article').inner_text()
  await page.locator('#evidenceQuery').focus();await page.evaluate('load(true)')
  assert await page.locator('#evidenceQuery').evaluate('(e)=>document.activeElement===e')
  assert await page.locator('#evidenceQuery').input_value()=='issue:60'
  await page.locator('#evidenceQuery').fill('impossible-token-monolith-test-99999')
  assert 'No matching' in await page.locator('#evidenceCount').inner_text()
  await page.locator('#evidenceQuery').fill('');await page.locator('#evidenceKind').select_option('all')
  await page.locator('#evidenceNext').click();assert 'Showing 26' in await page.locator('#evidenceCount').inner_text()
  print('Browser fixture: evidence search, bounded pages, focus-safe polling passed',flush=True)
  print('Real pilot synchronization verified:',p0['sync'],'ENGINE-011 and specialist issue records 60–63 present; diagnostics:',p0.get('sync_diagnostics'),flush=True)
  peer=await ctx.new_page();peer.on('pageerror',lambda e:(errors.append(str(e)),print('PEER PAGE ERROR:',str(e),flush=True)));await peer.goto(scoped('/',PILOT),wait_until='domcontentloaded');await peer.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')")
  await page.locator('#project').select_option(MON);await page.wait_for_function("document.getElementById('floorName').textContent==='MONOLITH STUDIO'");await page.wait_for_function('MonolithScene.ready()',timeout=15000)
  assert await peer.locator('#project').input_value()==PILOT
  await peer.evaluate('load()');assert await peer.locator('#project').input_value()==PILOT;assert (await view())['project']['repo']==MON
  v=await view();asset=v['scene']['assets'][0]['id'];assetpath='/scene-assets/'+v['scene']['id']+'/'+asset
  assert (await page.request.get(scoped(assetpath,MON))).ok;assert (await peer.request.get(scoped(assetpath,PILOT))).status==404
  assert (await page.request.post(scoped('/api/action',PILOT),headers={'Origin':BASE,'X-Monolith-Token':v['token']},data={'repo':MON,'op':'seen'})).status==400
  assert (await page.request.get(scoped('/api/view',PILOT))).ok
  await peer.reload(wait_until='domcontentloaded');await peer.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')");assert await page.locator('#project').input_value()==MON
  print('Concurrent browser tabs: independent selection, scoped assets, reload and cross-project write rejection passed',flush=True)
  h=(await view())['director_handoff'];assert h['id']=='MON-ART-003-handoff-2026-12-04-05' and h['all_sent']
  assert [a['id'] for a in h['parallel']]==['ART-F','QA-A'] and all(a['manual_record']['evidence'].endswith('7433343019') for a in h['parallel'])
  assert await page.locator('#workflowBriefing').get_by_text('CAP-A · trial-closed-blocked',exact=True).is_visible()
  assert await page.locator('#directorRouting').get_by_text('QA-A · trial-closed-blocked',exact=True).is_visible()
  assert await page.locator('#workflowBriefing').get_by_text('ART-B · delivered-technically-integrated',exact=True).is_visible()
  assert await page.locator('#workflowBriefing').get_by_text('Approval desk · normal',exact=True).is_visible()
  assert await page.locator('#workflowBriefing').get_by_text('Lead workstation · normal',exact=True).is_visible()
  assert await page.locator('#directorRouting').get_by_role('button',name='I already sent this prompt').count()==0
  assert (await view())['director_handoff']['awaiting_results']==[]
  assert await page.locator('#directorRouting').get_by_text('ART-F · delivered-verified',exact=True).is_visible()
  assert await page.locator('#workflowBriefing').get_by_text('ART-D · delivered-technically-integrated',exact=True).is_visible()
  assert await page.locator('#workflowBriefing').get_by_text('ART-E · delivered-technically-integrated',exact=True).is_visible()
  await page.locator('#overviewToggle').click();assert await page.locator('#studioOverview .roster-station').count()==len((await view())['project']['roles']);assert (await view())['studio_layout']['configured_workstations']==len((await view())['project']['roles']);assert not await page.locator('#sceneStage').is_visible();await page.locator('#overviewToggle').click();await page.wait_for_function('MonolithScene.ready()');await page.get_by_role('button',name='Open task desk',exact=True).click()
  mobile=await b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
  mobile.on('pageerror',lambda e:errors.append(str(e)))
  await mobile.goto(scoped('/',MON));await mobile.wait_for_function('MonolithScene.ready()')
  await mobile.locator('#stationOpen').click()
  assert await mobile.locator('#desk').is_visible()
  geom=await mobile.evaluate("()=>({width:document.documentElement.scrollWidth,viewport:innerWidth,headerBottom:document.querySelector('header').getBoundingClientRect().bottom,roleTop:document.getElementById('roleTitle').getBoundingClientRect().top,focus:document.activeElement.id})")
  assert geom['width']<=geom['viewport']+1 and geom['roleTop']>=max(0,geom['headerBottom']) and geom['focus']=='roleTitle',geom
  await mobile.locator('#backStudio').click();assert not await mobile.locator('#desk').is_visible()
  assert await mobile.locator('#stationOpen').evaluate('(e)=>document.activeElement===e')
  await mobile.locator('#sceneDetailToggle').click()
  await mobile.wait_for_function("MonolithScene.detail() && Math.abs(document.getElementById('officeCanvas').getBoundingClientRect().width-1600)<1")
  assert await mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  assert await mobile.locator('#sceneStage').evaluate('(e)=>e.scrollWidth>e.clientWidth')
  await mobile.locator('#sceneDetailToggle').click();assert not await mobile.evaluate('MonolithScene.detail()')
  await mobile.close()
  print('Mobile workstation focus, no horizontal overflow, and return-to-studio passed',flush=True)
  assert not (await page.request.post(BASE+'/api/lead-review',data={})).ok
  print('Browser fixture: ART-D history, ART-E historical result, ART-F verified diagnostic and QA-A closed blocked, exact roster overview, normal Lead workstation and no receipt mutation endpoint',flush=True)
  v=await view();r=await page.request.post(scoped('/api/action',MON),headers={'Origin':BASE,'X-Monolith-Token':v['token']},data={'repo':MON,'op':'dimensions','id':'MON-ART-003','dimensions':{'readiness':'await_decision'},'note':'CI-only recorded request; not creative acceptance'});assert r.ok,await r.text()
  await page.reload(wait_until='domcontentloaded');await page.locator('#project option').first.wait_for(state='attached');await page.get_by_role('button',name='Open task desk',exact=True).click()
  assert await page.locator('#workflowBriefing').get_by_text('Approval desk · pending-review',exact=True).is_visible()
  v=await view();assert not (next(t for t in v['project']['tasks'] if t['id']=='MON-ART-003')['dimensions'].get('creative_acceptance')=='accepted')
  print('Browser fixture: recorded handoffs suppress resend; approval desk projects explicit decision request without acceptance',flush=True)
  reg=await (await page.request.get(scoped('/api/art-registry',await page.locator('#project').input_value()))).json();assert reg['project']==MON and len(reg['batches'])==1 and reg['saved_review_selection'][0]['id']=='mon-art-003-b07-r999';assert reg['batches'][0]['creative_status']=='review-only';assert reg['batches'][0]['scene']['actors'][2]['role'] is None
  assert not (await page.request.post(BASE+'/api/art-registry',data={})).ok
  print('Actual runtime: verified saved registry scene, active-project read-only registry isolation passed',flush=True)
  await page.wait_for_function('MonolithScene.ready()',timeout=15000)
  assert await page.locator('#officeCanvas').evaluate('(c)=>c.width===1600&&c.height===900');canvas=page.locator('#officeCanvas');box=await canvas.bounding_box();await canvas.click(position={'x':box['width']*400/1600,'y':box['height']*600/900});assert 'Project Director' in await page.locator('#stationName').inner_text();assert await page.locator('#rolePortrait').is_visible();await page.wait_for_function("document.getElementById('rolePortrait').naturalWidth===512");print('Synthetic compatibility fixture: variable-size native scene, hotspot and portrait passed (not creative art)',flush=True)
  # Native detail view: CSS-pixel 1:1, internal scroll/pan, correct hit mapping after scrolling.
  await page.locator('#sceneDetailToggle').click();stage=page.locator('#sceneStage')
  await page.wait_for_function("MonolithScene.detail() && Math.abs(document.getElementById('officeCanvas').getBoundingClientRect().width-1600)<1")
  assert await stage.evaluate('(e)=>e.scrollWidth>e.clientWidth && e.scrollHeight>e.clientHeight && e.tabIndex===0')
  assert await page.locator('#sceneDetailToggle').get_attribute('aria-pressed')=='true'
  assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  await stage.evaluate('(e)=>{e.scrollLeft=200;e.scrollTop=200}');await stage.focus();await stage.press('ArrowRight')
  await page.wait_for_function("document.getElementById('sceneStage').scrollLeft>200")
  # If an attention marker is visible, its world-coordinate placement is independent of scrolling.
  marker=page.locator('#sceneAttention [data-attention-role=director]')
  if await marker.count():
   delta=await marker.evaluate("e=>{let c=document.getElementById('officeCanvas').getBoundingClientRect(),r=e.getBoundingClientRect(),p=meta.scene.approval_prop.rect;return Math.abs(r.left+r.width/2-c.left-(p[0]+p[2]/2))}")
   assert delta<2,delta
  await stage.evaluate('(e)=>{e.scrollLeft=300;e.scrollTop=400}')
  await canvas.click(position={'x':650,'y':650});assert await page.locator('#characterInfo').is_visible();await page.locator('#characterClose').click()
  await page.evaluate('load()');assert await page.evaluate('MonolithScene.detail()')
  await page.locator('#overviewToggle').click();assert await page.locator('#sceneDetailToggle').is_hidden();await page.locator('#overviewToggle').click();assert await page.evaluate('MonolithScene.detail()')
  await page.locator('#sceneDetailToggle').click();assert not await page.evaluate('MonolithScene.detail()');assert await stage.evaluate('(e)=>e.scrollLeft===0 && e.scrollTop===0')
  print('Native detail: 1:1 canvas, scroll keyboard pan, post-scroll hit mapping, refresh/overview persistence, fit restore passed',flush=True)
  box=await canvas.bounding_box()
  await canvas.click(position={'x':box['width']*650/1600,'y':box['height']*650/900})
  assert await page.locator('#characterInfo').is_visible()
  assert await page.locator('#characterName').inner_text()=='Companion fixture'
  await page.wait_for_function("document.getElementById('characterPortrait').naturalWidth===512")
  await page.locator('#characterClose').click()
  # Transparent margin and opaque mask must not inspect the companion.
  for x,y in [(590,610),(640,688)]:
   box=await canvas.bounding_box();await canvas.click(position={'x':box['width']*x/1600,'y':box['height']*y/900});assert not await page.locator('#characterInfo').is_visible(),(x,y)
  await canvas.focus();await canvas.press('ArrowRight');assert await page.evaluate("MonolithScene.selectedActor()")=='director'
  await canvas.focus();await canvas.press('ArrowLeft');assert await page.evaluate("MonolithScene.selectedActor()")=='companion'
  assert await page.locator('#characterInfo').is_visible();await page.locator('#characterClose').click()
  print('Browser fixture: transparent margin, opaque mask and keyboard cycling independent companion identity passed',flush=True)
  async def pixel(x,y):return await canvas.evaluate('(c,p)=>Array.from(c.getContext(\"2d\").getImageData(p[0],p[1],1,1).data)',[x,y])
  assert await pixel(900,690)==[16,32,48,255];assert await pixel(1200,810)==[68,102,119,255]
  # Isolated CI database: simulate recorded manual submission and working state, not actual agent activity.
  async def local_transition(state):
   v=await view();r=await page.request.post(scoped('/api/action',MON),headers={'Origin':BASE,'X-Monolith-Token':v['token']},data={'repo':MON,'op':'transition','id':'MON-ART-003','state':state,'note':'CI fixture only; no prompt sent'})
   assert r.ok,await r.text()
  await local_transition('ready');await local_transition('submitted');await local_transition('working')
  await page.reload(wait_until='domcontentloaded')
  await page.wait_for_function("MonolithScene.ready() && MonolithScene.positions()['art-fixture']?.clip==='walk'",timeout=15000)
  await page.wait_for_function("MonolithScene.positions()['art-fixture']?.arrived && MonolithScene.positions()['art-fixture']?.position[0]===1200 && MonolithScene.positions()['art-fixture']?.clip==='working'",timeout=10000)
  assert await pixel(900,690)==[68,102,119,255];assert await pixel(1200,810)==[16,32,48,255]
  print('Actual browser fixture: contact shadow follows moving feet and clears origin',flush=True)
  print('Actual browser fixture: independent NPC portrait, recorded-state path traversal and working clip passed',flush=True)
  for i in range(75):
   v=await view();q=v['project']
   if q.get('sync') and any(r['key']=='pr:2' for r in q['records']):break
   await asyncio.sleep(1)
  else:raise AssertionError('Actual Monolith sync incomplete: '+str({k:q.get(k) for k in ('sync','sync_phase','sync_error','sync_attempt','sync_diagnostics')}))
  assert not next(t for t in q['tasks'] if t['id']=='MON-ART-001')['eligible'];print('Real Monolith sync verified: specialist PR #2 observed, no duplicate activation',flush=True)
  await page.locator('#sceneDetailToggle').click();assert await page.evaluate('MonolithScene.detail()')
  await page.locator('#project').select_option(PILOT);await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')")
  assert await page.locator('#sceneDetailToggle').is_hidden() and not await page.evaluate('MonolithScene.detail()')
  assert await page.locator('#sceneStage').evaluate('(e)=>!e.classList.contains("native-detail") && e.scrollLeft===0 && e.scrollTop===0')
  assert await peer.locator('#project').input_value()==PILOT;await peer.close()
  assert not await page.locator('#workflowBriefing').is_visible();assert not await page.locator('#directorRouting').is_visible()
  assert await page.locator('#sceneStage').is_hidden() and await page.locator('#spacePending').is_visible();assert not await page.locator('#rolePortrait').is_visible();assert not errors,errors;print('Project-specific visual pack isolation, no page errors',flush=True);await b.close()
if __name__=='__main__':asyncio.run(main())
