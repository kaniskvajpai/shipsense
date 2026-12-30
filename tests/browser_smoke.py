"""Full production build smoke test; requires playwright and Chromium. Optional SCREENSHOT_DIR."""
import os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
port=8765; url=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port',str(port)],cwd=root)
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API not reachable')
 with sync_playwright() as p:
  launch={'headless':True,'args':['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']}
  if os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
   launch['executable_path']=os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
   launch['args']+=['--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist']
  browser=p.chromium.launch(**launch)
  page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
  errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url,wait_until='networkidle');page.get_by_role('button',name='Command centre',exact=True).click();page.get_by_role('heading',name='Command centre').wait_for()
  assert page.get_by_text('2,06,431',exact=True).is_visible()
  page.wait_for_timeout(800)
  assert page.locator('canvas').count()>0 or page.get_by_text('2D fallback · WebGL unavailable').is_visible()
  print('3D canvas:',page.locator('canvas').count(),flush=True)
  shot=os.getenv('SCREENSHOT_DIR')
  def capture(name):
   if shot:Path(shot).mkdir(exist_ok=True,parents=True);page.screenshot(path=str(Path(shot)/name),full_page=True)
  capture('shipsense-overview.png')
  for tab in ['ETA intelligence','Demand & capacity','Route replay','Warehouse network','Cost & pricing']:
   page.get_by_role('button',name=tab,exact=True).click();page.get_by_role('heading',name=tab,exact=True).wait_for()
   if tab=='Route replay':
    page.get_by_label('Historical route',exact=True).select_option('13')
    page.get_by_role('button',name='Historical driver sequence',exact=True).click()
    page.wait_for_timeout(900)
    assert page.get_by_label('Historical route',exact=True).input_value()=='13'
    capture('shipsense-route.png')
   if tab=='Warehouse network':
    page.get_by_role('slider').fill('4')
    assert page.get_by_text('11.99',exact=False).count()>0
    capture('shipsense-network.png')
   if tab=='Cost & pricing':
    page.get_by_label('Fixed hub cost / test period').fill('100000000')
    page.wait_for_timeout(800)
    assert page.get_by_text('Under your inputs',exact=True).is_visible()
   print('PASS',tab,flush=True)
  assert not errors,errors
  mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
  mobile.goto(url,wait_until='networkidle');mobile.get_by_role('button',name='Command centre',exact=True).click();mobile.get_by_role('heading',name='Command centre').wait_for()
  assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
  print('PASS mobile viewport; no horizontal page overflow',flush=True)
  browser.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
