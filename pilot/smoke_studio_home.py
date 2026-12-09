"""CI browser exercise of the management-only shell; synthetic image fixture, not private art."""
import base64,threading,tempfile,json
from pathlib import Path
from types import SimpleNamespace
from wsgiref.simple_server import make_server
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright
from hosted_runtime import HostedApplication
from launch import create_app
from studio_home import PROJECT,wrap,summarize
from test_hosted_runtime import TransactionFixture,SECRET,ORIGIN
from engine import NOW
def png(size,rgba):
 b=BytesIO();Image.new('RGBA',size,rgba).save(b,format='PNG');return b.getvalue()
def main():
 with tempfile.TemporaryDirectory() as td:
  store=TransactionFixture(Path(td)/'fixture.sqlite')
  geometry={'lead-top':([1130,110,430,137],[12,2,406,23]),'director-office':([145,110,985,137],[12,2,961,23]),'upper-2':([455,267,260,170],[12,2,236,23]),'lower-2':([455,573,260,151],[12,2,236,23]),'lower-5':([1295,573,270,151],[12,2,246,23])}
  bays={k:dict(rect=r,label=l,states={},insert=None) for k,(r,l) in geometry.items()}
  bays['lower-2'].update(insert=[35,28,180,123],states={'neutral':{'asset':'stage-lower-2-state-neutral'}})
  review=SimpleNamespace(public={'size':[1672,941],'stage':{'bays':bays}},files={'approved-base':png((1672,941),(40,50,60,255)),'stage-lower-2-state-neutral':png((180,123),(80,60,45,255))})
  def seed(e):
   e.seed(dict(repo=PROJECT,name='Studio',roles={'lead':'Lead','pixel-art':'Art','director':'Director'},tasks=[],records=[],captured=NOW(),source='synthetic browser fixture',build='Unknown',rules='test'))
   row=dict(kind='comment',key='comment:1',title='Fixture comment',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-1',state='recorded',updated=NOW(),body='## Review fixture\n\n**Approved test text** and `code`.\n\n- Item one\n- Item two\n\n| Name | Result |\n| --- | --- |\n| Test | Pass |\n\n![Fixture](https://raw.githubusercontent.com/'+PROJECT+'/main/fixture.png)\n\n![Unsafe](https://example.invalid/a.png)\n\n<script>window.bad=1</script>')
   original=summarize(e.view(PROJECT),review,False)['drafts']['lead']
   e.action(PROJECT,{'op':'studio_queue','items':[{'role':'lead','prompt':original}]})
   original_ticket=e.get(PROJECT)['studio_outbox'][0]['work_order']
   report=dict(version='1',project=PROJECT,role='lead',work_order=original_ticket,state='review',summary='Structured report fixture',next_action='Review verified evidence',blockers=[],deliveries=['Test fixture'],assignments=[])
   structured=dict(row,key='comment:2',url='https://github.com/'+PROJECT+'/issues/4#issuecomment-2',body='## Structured report\n\n'+chr(96)*3+'monolith-studio-report\n'+json.dumps(report)+'\n'+chr(96)*3)
   with e.db:
    for v in (row,structured):e.db.execute('INSERT INTO records VALUES(?,?,?)',(PROJECT,v['key'],json.dumps(v)))
  hq=SimpleNamespace(project=PROJECT,files={'lead-developer-neutral':png((40,40),(70,80,90,255)),'creative-director-neutral':png((40,40),(90,80,70,255))})
  def build(e,o,n):return wrap(create_app(e,offline=True,default_project=PROJECT,hosted_origin=o,request_nonce=n),e,review,n,hq=hq)
  app=HostedApplication(ORIGIN,SECRET,[PROJECT],store,seed,build)
  def local(env,start):
   env['HTTP_HOST']='private-test.example';env['wsgi.url_scheme']='https';env['HTTP_AUTHORIZATION']='Basic '+base64.b64encode(('director:'+SECRET).encode()).decode()
   if env.get('HTTP_ORIGIN'):env['HTTP_ORIGIN']=ORIGIN
   return app(env,start)
  server=make_server('127.0.0.1',0,local)
  threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:'+str(server.server_port)+'/')
    page.wait_for_selector('#scene .actor')
    assert page.locator('#team button').count()==5
    assert page.locator('#scene .station-hit').count()==5
    assert page.locator('#scene .station-mark').count()==4
    page.locator('#scene .station-mark img').first.wait_for()
    assert page.locator('#scene .station-mark img').count()==2
    assert page.locator('#scene .label').count()==5
    assert page.evaluate('document.documentElement.scrollHeight<=innerHeight+2')
    assert page.evaluate('document.querySelector("#scene").getBoundingClientRect().width>650')
    page.get_by_role('button',name='Review report',exact=True).click()
    assert 'Structured report fixture' in page.locator('#drawerBody').inner_text()
    page.get_by_role('button',name='Mark report reviewed').click()
    page.get_by_text('Report marked reviewed',exact=False).wait_for()
    assert page.locator('#drawerTitle').inner_text()=='Review saved'
    assert 'No outstanding report reviews' in page.locator('#drawerBody').inner_text()
    page.get_by_role('button',name='Return to studio',exact=True).click()
    assert page.locator('#next').inner_text()=='Open inbox'
    assert 'All report reviews up to date' in page.locator('#attentionText').inner_text()
    page.locator('#team button').filter(has_text='Lead Developer').click()
    assert 'Previous instruction already reviewed' in page.locator('#drawerBody').inner_text()
    assert page.get_by_role('button',name='Queue instruction and open ChatGPT',exact=True).count()==0
    assert len(page.context.pages)==1
    page.get_by_role('button',name='View previous report').click()
    assert 'Original next action (at publication)' in page.locator('#drawerBody').inner_text()
    page.locator('#close').click()
    original=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    assert original['draft_eligibility']['lead']=='reviewed'
    # Exercise the stale client replay directly through the protected fixture API.
    code=page.evaluate("""async m=>{const r=await fetch('/api/action?project=flyingdurian%2FMonolith-Studio',{method:'POST',headers:{'Content-Type':'application/json','X-Monolith-Token':m.token},body:JSON.stringify({repo:m.project,op:'studio_queue',items:[{role:'lead',prompt:m.drafts.lead}]})});return r.status}""",original)
    assert code==400,code
    repeated=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    assert repeated['outbox']==original['outbox']
    print('Reviewed instruction cannot be requeued or opened: verified',flush=True)
    page.route('https://raw.githubusercontent.com/**',lambda route:route.fulfill(status=200,content_type='image/png',body=png((40,40),(80,60,45,255))))
    assert not page.locator('#activity .history-toggle').evaluate('(e)=>e.open')
    page.locator('#activity .history-toggle summary').click()
    page.locator('#activity button').filter(has_text='Review fixture').click()
    assert page.locator('.formatted h2').inner_text()=='Review fixture'
    assert page.locator('.formatted strong').inner_text()=='Approved test text'
    assert page.locator('.formatted li').count()==2
    assert page.locator('.formatted td').count()==2
    assert not page.locator('.formatted script').count()
    assert 'Image unavailable: Unsafe' in page.locator('.formatted').inner_text()
    page.get_by_role('button',name='Load image · Fixture').click()
    page.locator('.formatted img').wait_for(state='visible')
    assert page.locator('.formatted img').evaluate('(img) => img.decode().then(() => img.naturalWidth>0)')
    page.locator('#close').click()
    page.get_by_role('button',name='Assets',exact=True).click()
    assert page.locator('.asset-preview').count()==2
    page.locator('#close').click()
    page.locator('#team button').filter(has_text='Pixel Art Director').click()
    assert page.locator('#drawer').is_visible()
    assert 'Pixel Art Director' in page.locator('#drawerTitle').inner_text()
    assert page.get_by_role('button',name='Queue instruction and open ChatGPT').count()==1
    assert 'Suggested next instruction' in page.locator('#drawerBody').inner_text()
    page.locator('#close').click()
    page.get_by_role('button',name='Creative Director · You').click()
    assert page.get_by_role('button',name='Open Director inbox').count()==1
    page.locator('#close').click()
    # A genuinely distinct single-recipient instruction must select its own ticket
    # and launch the intercepted destination while retaining the studio tab.
    lead_url='https://chatgpt.com/g/g-p-'+'a'*32+'/c/11111111-1111-4111-8111-111111111111'
    art_url='https://chatgpt.com/c/22222222-2222-4222-8222-222222222222'
    page.context.route('https://chatgpt.com/**',lambda route:route.fulfill(status=200,content_type='text/html',body='<p>Private conversation fixture</p>'))
    assert page.evaluate("['https://chatgpt.com/','https://chatgpt.com/share/11111111-1111-4111-8111-111111111111','https://evil.example/c/11111111-1111-4111-8111-111111111111','https://chatgpt.com/c/11111111-1111-4111-8111-111111111111?prompt=test','https://chatgpt.com/c/11111111-1111-4111-8111-111111111111#fragment'].every(v=>validDestination(v)===null)")
    origin=page.url
    page.locator('#team button').filter(has_text='Lead Developer').click()
    page.get_by_role('button',name='Prepare a distinct instruction').click()
    lead_input=page.locator('textarea[aria-label="Instruction for Lead Developer"]')
    assert lead_input.input_value()==''
    lead_input.fill(original['drafts']['lead'])
    page.get_by_role('button',name='Queue single instruction and open ChatGPT').click()
    assert 'Instruction is no longer new' in page.locator('#drawerBody').inner_text()
    assert len(page.context.pages)==1
    lead_input.fill('Verify distinct synthetic Lead handoff evidence only')
    page.get_by_role('button',name='Queue single instruction and open ChatGPT').click()
    page.get_by_text('Not configured. Navigation',exact=False).wait_for()
    assert len(page.context.pages)==1
    assert page.get_by_role('button',name='Copy continuation prompt').count()==0
    saved=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    page.get_by_role('button',name='Configure private destination',exact=True).click()
    address=page.locator('input[aria-label="Private conversation address"]')
    address.fill(lead_url)
    page.get_by_role('button',name='Save private destination').click()
    assert 'confirm project membership' in page.locator('#drawerBody').inner_text()
    page.get_by_role('checkbox').check()
    address.fill('https://chatgpt.com/share/11111111-1111-4111-8111-111111111111')
    page.get_by_role('button',name='Save private destination').click()
    assert 'Shared links' in page.locator('#drawerBody').inner_text()
    address.fill(lead_url)
    page.get_by_role('button',name='Save private destination').click()
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    with page.context.expect_page() as lead_opened:
     page.get_by_role('button',name='Reselect ticket and open ChatGPT').click()
    lead_popup=lead_opened.value
    lead_popup.wait_for_url(lead_url)
    lead_popup.get_by_text('Private conversation fixture').wait_for()
    assert page.url==origin
    lead_model=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    pending_lead=[q for q in lead_model['outbox'] if q['role']=='lead' and q['lifecycle']=='pending']
    assert len(pending_lead)==1 and lead_model['handoff']['work_order']==pending_lead[0]['work_order']
    assert lead_model['outbox'][0]==original['outbox'][0]
    assert lead_model['outbox']==saved['outbox']
    assert lead_url not in json.dumps(lead_model)
    assert page.evaluate("destination('lead')")==lead_url
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    assert page.locator('#drawerBody textarea[aria-label="Instruction for Lead Developer"]').count()==0
    assert pending_lead[0]['work_order'] in page.locator('#drawerBody').inner_text()
    assert 'Execution not confirmed' in page.locator('#drawerBody').inner_text()
    page.get_by_text('Show prepared continuation',exact=True).click()
    assert pending_lead[0]['work_order'] in page.get_by_role('textbox',name='Exact assignment continuation').input_value()
    lead_popup.close()
    print('Distinct single-recipient handoff fixture: observed',flush=True)
    page.locator('#close').click();page.reload();page.wait_for_selector('#scene .actor')
    assert page.locator('#next').inner_text()=='Continue assignment'
    page.locator('#next').click()
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    assert pending_lead[0]['work_order'] in page.locator('#drawerBody').inner_text()
    page.get_by_role('button',name='Return to studio',exact=True).click()
    page.get_by_role('button',name='Notifications').click()
    assert 'Awaiting normal-chat confirmation' in page.locator('#drawerBody').inner_text()
    assert page.get_by_role('link',name='Open Monolith plugin in ChatGPT').count()==0
    page.locator('#close').click()
    page.locator('#team button').filter(has_text='Lead Developer').click()
    assert 'Awaiting activation' in page.locator('#drawerBody').inner_text()
    assert page.get_by_role('button',name='Queue instruction and open ChatGPT').count()==0
    page.get_by_role('button',name='Continue saved assignment').click()
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    assert pending_lead[0]['work_order'] in page.locator('#drawerBody').inner_text()
    page.get_by_role('button',name='Return to studio',exact=True).click()
    page.locator('#team button').filter(has_text='Pixel Art Director').click()
    page.get_by_role('button',name='Configure private destination',exact=True).click()
    address=page.locator('input[aria-label="Private conversation address"]')
    address.fill(lead_url)
    page.get_by_role('checkbox').check()
    page.get_by_role('button',name='Save private destination').click()
    assert 'already bound' in page.locator('#drawerBody').inner_text()
    address.fill(art_url)
    page.get_by_role('button',name='Save private destination').click()
    # Intercept only the destination; the private WSGI write is not mocked.
    # The permitted-popup path must really create a distinct browser page.
    assert page.evaluate("typeof window.open === 'function' && typeof openDrawer === 'function' && window.open !== openDrawer")
    with page.context.expect_page() as opened:
     page.get_by_role('button',name='Queue instruction and open ChatGPT').click()
    popup=opened.value
    popup.wait_for_url(art_url)
    popup.get_by_text('Private conversation fixture').wait_for()
    fallback=page.get_by_role('link',name='Open configured private conversation')
    fallback.wait_for(state='visible')
    assert fallback.get_attribute('href')==art_url
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    assert 'Execution not confirmed' in page.locator('#drawerBody').inner_text()
    assert fallback.get_attribute('target')=='_blank'
    assert 'noopener' in fallback.get_attribute('rel')
    assert page.url==origin
    assert page.locator('#scene .actor').is_visible()
    popup.close()
    print('Separate-tab navigation fixture: observed',flush=True)
    page.locator('#close').click()
    page.locator('#team button').filter(has_text='Pixel Art Director').click()
    assert 'Awaiting activation' in page.locator('#drawerBody').inner_text()
    assert page.get_by_role('button',name='Continue saved assignment').count()==1
    page.get_by_role('button',name='Continue saved assignment').click()
    assert page.locator('#drawerTitle').inner_text()=='Assignment receipt'
    model=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    assert model['handoff']['role']=='pixel-art'
    assert model['handoff']['work_order']==next(q['work_order'] for q in model['outbox'] if q['role']=='pixel-art')
    assert all(q['state']=='queued-not-activated' for q in model['outbox'])
    assert sorted(q['lifecycle'] for q in model['outbox'])==['pending','pending','reviewed']
    assert model['outbox'][0]==original['outbox'][0]
    # Force the browser's popup-blocked branch. Re-select the same ticket only.
    page.evaluate("() => { window.open = () => null; }")
    page.get_by_role('button',name='Reopen ChatGPT for this ticket').click()
    page.get_by_text('New tab unavailable.',exact=False).wait_for()
    assert page.get_by_role('link',name='Open configured private conversation').get_attribute('target')=='_blank'
    # Simulate an expired selection response without changing fixture storage.
    page.route('**/api/home?*',lambda route:route.fulfill(response=route.fetch(),json={**model,'handoff':None}))
    page.get_by_role('button',name='Return to studio',exact=True).click()
    page.reload();page.wait_for_selector('#scene .actor')
    page.locator('#team button').filter(has_text='Pixel Art Director').click()
    page.get_by_role('button',name='Continue saved assignment').click()
    assert 'Selection not current' in page.locator('#drawerBody').inner_text()
    assert page.get_by_role('link',name='Open configured private conversation').count()==0
    assert page.get_by_role('button',name='Reselect ticket and open ChatGPT').count()==1
    page.unroute('**/api/home?*')
    page.evaluate("() => { window.open = () => null; }")
    page.get_by_role('button',name='Reselect ticket and open ChatGPT').click()
    page.get_by_text('New tab unavailable.',exact=False).wait_for()
    print('Persistent receipt, exact continuation and expired selection recovery verified',flush=True)
    after=page.evaluate("async()=>await (await fetch('/api/home?project=flyingdurian%2FMonolith-Studio')).json()")
    assert after['outbox']==model['outbox']
    assert art_url not in json.dumps(after) and lead_url not in json.dumps(after)
    assert page.evaluate("destination('lead')")==lead_url
    assert page.evaluate("destination('pixel-art')")==art_url
    print('Private role binding, invalid/shared URL rejection, local persistence and unconfigured fail-closed routing verified',flush=True)
    assert after['handoff']['work_order']==model['handoff']['work_order']
    assert page.url==origin
    assert not errors,errors
    browser.close()
  finally:server.shutdown();server.server_close()
 print('Management home synthetic browser: desktop fit, default seated layer, same-screen detail, persisted outbox passed')
if __name__=='__main__':main()
