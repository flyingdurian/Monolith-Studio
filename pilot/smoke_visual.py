"""Chromium UI exercise. --real uses real loopback HTTP; default injects WSGI transport only."""
import asyncio, tempfile, json, io, argparse, os, base64
from pathlib import Path
from playwright.async_api import async_playwright
from checkpoint import Studio,upgrade
from original_checkpoint import apply_m12,seed_monolith
from launch import create_app
async def main(real=False,out=Path('/mnt/data')):
 with tempfile.TemporaryDirectory() as t:
  e=Studio(Path(t)/'db');upgrade(e,json.loads(Path('seed.json').read_text()));apply_m12(e);seed_monolith(e);app=create_app(e)
  def call(path,method='GET',data=None,token=None):
   s=[];raw=(data or '').encode();env={'PATH_INFO':path,'REQUEST_METHOD':method,'HTTP_HOST':'127.0.0.1:19001','HTTP_ORIGIN':'http://127.0.0.1:19001','HTTP_X_MONOLITH_TOKEN':token,'CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw)};body=b''.join(app(env,lambda st,h:s.append(st)));return [int(s[0].split()[0]),body.decode()]
  async with async_playwright() as p:
   kwargs={'executable_path':'/usr/bin/chromium','args':['--no-sandbox']} if Path('/usr/bin/chromium').exists() else {}
   b=await p.chromium.launch(headless=True,**kwargs);page=await b.new_page(viewport={'width':1600,'height':1050},device_scale_factor=1);errs=[];page.on('pageerror',lambda x:(errs.append(str(x)),print('PAGE ERROR:',x,flush=True)));page.set_default_timeout(7000)
   if real:await page.goto('http://127.0.0.1:19001',wait_until='domcontentloaded')
   else:
    await page.expose_function('testTransport',call);await page.evaluate("window.fetch=async(path,opts={})=>{let [status,body]=await window.testTransport(path,opts.method||'GET',opts.body||null,opts.headers?.['X-Monolith-Token']||null);return {ok:status===200,json:async()=>JSON.parse(body)}}")
    html=Path('index.html').read_text().replace('<script src="/office.js"></script>','<script>'+Path('office.js').read_text()+'</script>');html=html.replace('/assets/crew-atlas.png','data:image/png;base64,'+base64.b64encode(Path('assets/crew-atlas.png').read_bytes()).decode());await page.set_content(html)
   await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')");await page.wait_for_function('MonolithOffice.atlasReady()');print('loaded original sprite atlas',flush=True);await page.screenshot(path=str(out/'monolith-m12-floor.png'),timeout=5000);canvas=page.locator('#officeCanvas');box=await canvas.bounding_box();await canvas.click(position={'x':box['width']*93/640,'y':box['height']*290/400});assert 'QA Engineer' in await page.locator('#stationName').inner_text();assert await page.locator('#desk').is_visible();await page.get_by_role('button',name='Prepare prompt',exact=True).first.click();await page.screenshot(path=str(out/'monolith-m12-desk.png'),timeout=5000);assert 'Rainline Yard 01' in await page.locator('#tasks pre').inner_text();await page.locator('#project').select_option('flyingdurian/Monolith-Studio');await page.wait_for_function("document.getElementById('floorName').textContent==='MONOLITH STUDIO'");await page.get_by_role('button',name='Pixel Art Director',exact=True).first.click();assert 'MON-ART-001' in await page.locator('#stationTask').inner_text();await page.get_by_role('button',name='Hide task desk').click();await page.screenshot(path=str(out/'monolith-m12-art.png'),timeout=5000)
   if real:
    await page.locator('#project').select_option('flyingdurian/stickman-vancouver');await page.wait_for_function("document.getElementById('floorName').textContent.includes('STICKMAN')");await page.wait_for_function("document.getElementById('fresh').textContent.includes('Last local GitHub sync:')",timeout=90000);print('Actual background GitHub sync verified',flush=True)
   print('UI checks passed, page errors:',errs,flush=True);assert not errs;await b.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--real',action='store_true');a.add_argument('--out',type=Path,default=Path('/mnt/data'));args=a.parse_args();asyncio.run(main(args.real,args.out))
