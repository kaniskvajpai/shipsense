"""Verify every workspace through the compiled FastAPI app."""
import os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];url='http://127.0.0.1:8767'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port','8767'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
tabs=['Spatial command','Command centre','ETA intelligence','Demand & capacity','Route replay','Warehouse network','Cost & pricing']
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API unreachable')
 with sync_playwright() as p:
  args=['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage','--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist']
  b=p.chromium.launch(headless=True,executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'),args=args)
  page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  shots=Path(os.getenv('SCREENSHOT_DIR','/tmp/unified-shots'));shots.mkdir(parents=True,exist_ok=True)
  page.goto(url,wait_until='networkidle');page.locator('.twin-world .scene-canvas canvas').wait_for(timeout=15000)
  for i,tab in enumerate(tabs):
   page.get_by_role('button',name=tab,exact=True).click()
   assert page.locator('.twin-top').is_visible() and page.locator('.twin-rail').is_visible()
   assert page.get_by_role('button',name=tab,exact=True).get_attribute('aria-current')=='page'
   if i: page.get_by_role('heading',name=tab,exact=True).wait_for()
   if tab=='Demand & capacity':
    page.get_by_label('Historical demand date').fill('0')
    assert page.get_by_role('heading',name='Regional demand · 09-25').is_visible()
    page.get_by_label('Demand region').select_option(index=1)
    page.get_by_label('Orders per rider day').fill('100')
    assert page.locator('.scenario-readout strong').inner_text().isdigit()
   if tab=='Route replay':
    page.get_by_label('Historical route').select_option('7')
    page.locator('.route-workbench .scene-canvas canvas').wait_for()
    page.get_by_role('button',name='Play route replay').click()
    page.wait_for_timeout(1100)
    assert int(page.get_by_label('Route replay position').input_value())>0
    page.get_by_role('button',name='Pause route replay').click()
    page.get_by_label('Route replay position').fill('20')
    assert 'Stop 21' in page.locator('.timeline-track').inner_text()
   if tab=='Cost & pricing':
    page.locator('.cost-row').first.wait_for(); assert page.locator('.cost-row').count()==4
    page.locator('.cost-row').nth(1).click()
    assert page.locator('.forecast-strip strong').first.inner_text()=='2'
    page.get_by_label('Assumed fee per order').fill('30')
    page.wait_for_timeout(700)
    assert page.locator('.cost-row').count()==4
    assert '-' not in page.locator('.forecast-strip strong').last.inner_text()
    page.get_by_role('button',name='Reset assumptions').click()
    page.wait_for_timeout(700);assert page.locator('.cost-row').count()==4
   page.screenshot(path=str(shots/f'{i}-{tab.replace(" ","-").replace("&","and")}.png'))
   print('PASS desktop',tab,flush=True)
  page.get_by_role('button',name='AI Copilot',exact=True).click()
  page.get_by_role('button',name='Compare 3 hubs',exact=True).click()
  page.locator('.message-bubble.assistant').filter(has_text='14.68 km').wait_for()
  page.get_by_role('button',name='Open relevant view',exact=True).click()
  assert page.get_by_label('Scenario hub count').input_value()=='3'
  assert not errors,errors
  mobile=b.new_page(viewport={'width':390,'height':844});mobile.on('pageerror',lambda e:errors.append(str(e)));mobile.goto(url,wait_until='networkidle')
  for tab in tabs:
   mobile.get_by_role('button',name=tab,exact=True).click()
   mobile.wait_for_timeout(250)
   w=mobile.evaluate('[document.documentElement.scrollWidth,innerWidth]')
   assert w[0]<=w[1]+1,(tab,w)
   print('PASS mobile',tab,flush=True)
  assert not errors,errors
  b.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
