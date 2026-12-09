"""Browser test with synthetic ambient pixels, never production artwork."""
import asyncio,tempfile,json,threading,os,urllib.request,urllib.error,base64,hashlib
from pathlib import Path
from playwright.async_api import async_playwright
from launch import create_app,ThreadedServer,make_server
from checkpoint import upgrade
from original_checkpoint import apply_m12,seed_monolith
from coordination import CoordinationStudio,apply_reset
from scene_pack import ScenePack
from test_ambient import ambient_fixture
from test_scene import png
from direction_c import apply_direction_c

async def main():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);m=ambient_fixture(root/'scene');e=CoordinationStudio(root/'db');upgrade(e,json.loads(Path('seed.json').read_text()));apply_m12(e);seed_monolith(e);apply_reset(e);apply_direction_c(e)
  # Synthetic static prop states for viewport marker geometry; no production art or decisions.
  for ident,color in [('test-desk-normal',b'\x21\x45\x67\xff'),('test-desk-pending',b'\x98\x76\x54\xff')]:
   data=png(32,24,lambda x,y:color);path=ident+'.png';(root/'scene'/path).write_bytes(data);m['assets'].append(dict(id=ident,path=path,size=[32,24],sha256=hashlib.sha256(data).hexdigest(),filter='nearest',license='test-only',provenance='synthetic fixture'))
  m['approval_prop']=dict(rect=[1000,650,32,24],z=680,normal='test-desk-normal',**{'pending-review':'test-desk-pending'},hotspot=dict(role='director',rect=[1000,650,32,24]));(root/'scene'/'scene.json').write_text(json.dumps(m))
  with e.lock,e.db:
   p=e.get(m['project']);t=next(t for t in p['tasks'] if t['id']=='MON-ART-003');t.update(stale=False,observed_blocker=False);t.setdefault('dimensions',{}).update(readiness='await_decision',creative_acceptance='pending');e.save(p)
  srv=make_server('127.0.0.1',19001,create_app(e,ScenePack(root/'scene')),server_class=ThreadedServer);threading.Thread(target=srv.serve_forever,daemon=True).start()
  try:
   async with async_playwright() as p:
    opts={'executable_path':'/usr/bin/chromium','args':['--no-sandbox']} if Path('/usr/bin/chromium').exists() else {}
    b=await p.chromium.launch(headless=True,**opts);errors=[]
    for reduced in ('no-preference','reduce'):
     page=await b.new_page(viewport={'width':1200,'height':850},reduced_motion=reduced);page.on('pageerror',lambda e:errors.append(str(e)))
     if os.environ.get('MONOLITH_LOCAL_TEST_BRIDGE')=='1':
      # Local sandbox Chromium disallows loopback navigation; bridge actual HTTP only.
      def transport(path,method='GET',data=None,token=None):
       headers={'Origin':'http://127.0.0.1:19001','Content-Type':'application/json'}
       if token:headers['X-Monolith-Token']=token
       req=urllib.request.Request('http://127.0.0.1:19001'+path,data=data.encode() if data else None,headers=headers,method=method)
       try:r=urllib.request.urlopen(req,timeout=15)
       except urllib.error.HTTPError as ex:r=ex
       with r:return [r.status,base64.b64encode(r.read()).decode(),r.headers.get('Content-Type','application/octet-stream')]
      await page.expose_function('localTransport',transport)
      await page.evaluate("""(()=>{window.fetch=async(path,opts={})=>{let [status,body]=await localTransport(path,opts.method||'GET',opts.body||null,opts.headers?.['X-Monolith-Token']||null);return {ok:status===200,status,json:async()=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(body),x=>x.charCodeAt(0))))}};const d=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get:d.get,set:function(v){if(v.startsWith('/'))localTransport(v).then(([s,b,m])=>{d.set.call(this,s===200?'data:'+m+';base64,'+b:'data:image/png;base64,invalid')});else d.set.call(this,v)}})})()""")
      html=Path('index.html').read_text()
      for f in ['office.js','scene-motion.js','scene-pack.js','studio_overview.js']:html=html.replace('<script src="/'+f+'"></script>','<script>'+Path(f).read_text()+'</script>')
      await page.set_content(html);await page.locator('#project option').first.wait_for(state='attached');await page.locator('#project').select_option('flyingdurian/Monolith-Studio')
     else:await page.goto('http://127.0.0.1:19001/?project=flyingdurian%2FMonolith-Studio')
     await page.wait_for_function('MonolithScene.ready()');await page.locator('#ambientToggle').wait_for()
     pixel="Array.from(document.querySelector('#officeCanvas').getContext('2d').getImageData(110,110,1,1).data).join(',')"
     frames=set();before=await page.evaluate('MonolithScene.positions()')
     for _ in range(12):frames.add(await page.evaluate(pixel));await page.wait_for_timeout(60)
     assert len(frames)==(2 if reduced=='no-preference' else 1),frames
     assert await page.evaluate('MonolithScene.positions()')==before
     if reduced=='no-preference':
      marker=page.locator('#sceneAttention [data-attention-role=director]');await marker.wait_for(state='visible')
      await page.locator('#sceneDetailToggle').click();stage=page.locator('#sceneStage')
      await page.wait_for_function("MonolithScene.detail() && Math.abs(document.getElementById('officeCanvas').getBoundingClientRect().width-1600)<1")
      await stage.evaluate('(e)=>{e.scrollLeft=400;e.scrollTop=380}')
      delta=await marker.evaluate("e=>{let c=document.getElementById('officeCanvas').getBoundingClientRect(),r=e.getBoundingClientRect();return [Math.abs(r.left+r.width/2-c.left-1016),Math.abs(r.bottom-c.top-(650-12))]}")
      assert max(delta)<2,delta
      assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
      await page.locator('#sceneDetailToggle').click();assert not await page.evaluate('MonolithScene.detail()')
      print('Native detail: scrolled attention marker stays aligned to exact authored prop coordinates')
      assert await page.locator('#ambientToggle').get_attribute('aria-pressed')=='true'
      await page.locator('#ambientToggle').click();first=await page.evaluate(pixel);await page.wait_for_timeout(600);assert await page.evaluate(pixel)==first=='255,0,0,255'
      await page.locator('#ambientToggle').click();await page.emulate_media(reduced_motion='reduce')
      await page.wait_for_function("document.getElementById('ambientToggle').disabled")
     assert await page.locator('#ambientToggle').is_disabled()
     assert await page.locator('#ambientToggle').get_attribute('aria-pressed')=='false'
     assert 'reduced motion' in await page.locator('#ambientToggle').inner_text()
     first=await page.evaluate(pixel);await page.wait_for_timeout(600);assert await page.evaluate(pixel)==first=='255,0,0,255'
     await page.emulate_media(reduced_motion='no-preference');await page.wait_for_function("!document.getElementById('ambientToggle').disabled")
     assert await page.locator('#ambientToggle').get_attribute('aria-pressed')=='true'
     await page.close()
    assert not errors,errors;await b.close();print('Ambient browser fixture passed: two frames, stationary actor, reduced motion, off=first frame, no page errors')
  finally:srv.shutdown();srv.server_close();e.db.close()
if __name__=='__main__':asyncio.run(main())
