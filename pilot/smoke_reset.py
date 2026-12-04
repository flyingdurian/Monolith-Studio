"""Actual loopback/Chromium smoke; no writes to GitHub, no creative review artifacts."""
import asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright

BASE='http://127.0.0.1:19001';PILOT='flyingdurian/stickman-vancouver';MON='flyingdurian/Monolith-Studio'
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(headless=True);page=await b.new_page(viewport={'width':1600,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(BASE,wait_until='domcontentloaded');await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')");await page.get_by_role('button',name='Open task desk',exact=True).click()
  async def view():return await (await page.request.get(BASE+'/api/view')).json()
  v=await view();p0=v['project'];assert p0['repo']==PILOT;assert all(not t['eligible'] for t in p0['tasks'] if t.get('candidate_dependency'));assert next(c for c in p0['candidate_history'] if c['candidate']['version']=='Rainline Yard 01')['qa_reviewed'];assert not next(t for t in p0['tasks'] if t['id']=='ART-005')['eligible']
  ready=next((t for t in p0['tasks'] if t['id']=='ENGINE-011' and t['eligible']),None)
  if ready:
   await page.locator('#floorRoles').get_by_role('button',name='Lead Developer',exact=True).click();await page.get_by_role('button',name='Prepare prompt',exact=True).first.click();assert 'ENGINE-011' in await page.locator('#tasks pre').inner_text();print('Current Lead activation prompt prepared (not submitted)',flush=True)
  # Real read-only GitHub sync: exact new issue IDs must appear in records.
  for i in range(75):
   v=await view();p0=v['project']
   if p0.get('sync') and all(any(r['key']=='issue:'+str(n) for r in p0['records']) for n in [60,61,62,63]):break
   await asyncio.sleep(1)
  else:raise AssertionError('Actual pilot background synchronization incomplete: '+str(p0.get('sync_error')))
  print('Real pilot synchronization verified:',p0['sync'],'ENGINE-011 and specialist issue records 60–63 present',flush=True)
  await page.locator('#project').select_option(MON);await page.wait_for_function("document.getElementById('floorName').textContent==='MONOLITH STUDIO'");await page.wait_for_function('MonolithScene.ready()',timeout=15000)
  assert await page.locator('#officeCanvas').evaluate('(c)=>c.width===1600&&c.height===900');canvas=page.locator('#officeCanvas');box=await canvas.bounding_box();await canvas.click(position={'x':box['width']*400/1600,'y':box['height']*600/900});assert 'Project Director' in await page.locator('#stationName').inner_text();assert await page.locator('#rolePortrait').is_visible();await page.wait_for_function("document.getElementById('rolePortrait').naturalWidth===512");print('Synthetic compatibility fixture: variable-size native scene, hotspot and portrait passed (not creative art)',flush=True)
  for i in range(75):
   v=await view();q=v['project']
   if q.get('sync') and any(r['key']=='pr:2' for r in q['records']):break
   await asyncio.sleep(1)
  else:raise AssertionError('Actual Monolith background synchronization incomplete: '+str(q.get('sync_error')))
  assert not next(t for t in q['tasks'] if t['id']=='MON-ART-001')['eligible'];print('Real Monolith sync verified: specialist PR #2 observed, no duplicate activation',flush=True)
  await page.locator('#project').select_option(PILOT);await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')")
  assert await page.locator('#officeCanvas').evaluate('(c)=>c.width===640&&c.height===400');assert not await page.locator('#rolePortrait').is_visible();assert not errors,errors;print('Project-specific visual pack isolation, no page errors',flush=True);await b.close()
if __name__=='__main__':asyncio.run(main())
