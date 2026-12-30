"""Production bundle smoke: real offline WebGL/replay, grounded chat and weather UI."""
import os,subprocess,sys,time,urllib.request,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];port=8767;url=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port',str(port)],cwd=root)
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API unreachable')
 with sync_playwright() as p:
  launch={'headless':True,'args':['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']}
  if os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
   launch['executable_path']=os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE'];launch['args']+=['--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist']
  b=p.chromium.launch(**launch)
  page=b.new_page(viewport={'width':1440,'height':960},device_scale_factor=1)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  shots=Path(os.getenv('SCREENSHOT_DIR','/tmp/shipsense-v3'));shots.mkdir(parents=True,exist_ok=True)
  def capture(name):page.screenshot(path=str(shots/name),full_page=True)
  page.goto(url,wait_until='networkidle')
  page.locator('.twin-world .scene-canvas canvas').wait_for()
  assert page.get_by_text('Spatial Command Centre',exact=True).is_visible()
  page.get_by_label('Scenario hub count',exact=True).select_option('3')
  assert page.locator('.twin-number').get_by_text('14.68',exact=False).is_visible()
  capture('shipsense-v3-spatial.png')
  page.get_by_role('button',name='Current weather',exact=True).click()
  page.get_by_label('Weather city').wait_for()
  page.wait_for_timeout(1200)
  # Cloud access may be unavailable; accept only actual current data or explicit unavailable indication.
  page.locator('.weather-content').get_by_text('Separate current context.',exact=False).wait_for()
  page.wait_for_timeout(14000 if page.get_by_text('Fetching Open-Meteo estimates…').count() else 100)
  assert page.locator('.weather-temp').count() or page.get_by_text('Current weather unavailable.',exact=False).count()
  print('Weather:',page.locator('.weather-temp').inner_text() if page.locator('.weather-temp').count() else 'unavailable explicitly',flush=True)
  capture('shipsense-v3-weather.png')
  page.get_by_role('button',name='Current weather',exact=True).click()
  page.get_by_role('button',name='Open route replay',exact=True).click()
  page.locator('.twin-world .scene-canvas canvas').wait_for()
  page.get_by_role('button',name='Play route replay',exact=True).click()
  page.wait_for_timeout(1100);assert int(page.get_by_label('Route replay position').input_value())>0
  page.get_by_role('button',name='Pause route replay',exact=True).click()
  page.get_by_label('Replay speed').select_option('2');page.get_by_label('Route replay position').fill('20')
  assert 'Stop 21' in page.locator('.timeline-track').inner_text()
  capture('shipsense-v3-replay.png');print('PASS historical sequence playback',flush=True)
  page.get_by_role('button',name='AI Copilot',exact=True).click()
  page.get_by_role('button',name='Compare 3 hubs',exact=True).click()
  page.locator('.message-bubble.assistant').filter(has_text='14.68 km').wait_for()
  capture('shipsense-v3-copilot.png')
  page.get_by_role('button',name='Open relevant view',exact=True).click()
  assert page.get_by_label('Scenario hub count').input_value()=='3'
  page.get_by_role('button',name='AI Copilot',exact=True).click()
  page.get_by_label('Ask Copilot',exact=True).fill('Route 7 best method')
  page.get_by_role('button',name='Send question',exact=True).click()
  page.locator('.message-bubble.assistant').filter(has_text='Route 7:').wait_for()
  page.get_by_role('button',name='Open relevant view',exact=True).last.click()
  assert page.get_by_label('Historical route').input_value()=='7'
  print('PASS copilot verified facts and selected view actions',flush=True)
  for tab in ['Command centre','ETA intelligence','Demand & capacity','Route replay','Warehouse network','Cost & pricing']:
   page.get_by_role('button',name=tab,exact=True).click();page.get_by_role('heading',name=tab,exact=True).wait_for()
   if tab=='ETA intelligence':
    page.get_by_role('heading',name='External-city generalization').wait_for()
    assert page.get_by_text('Jilin external city',exact=True).is_visible()
   print('PASS',tab,flush=True)
  page.get_by_role('button',name='Spatial command',exact=True).click()
  page.get_by_role('button',name='Network',exact=True).click()
  # Explicitly test unavailable provider fallback without claiming live tiles worked.
  page.route('https://tiles.openfreemap.org/**',lambda route:route.abort())
  page.get_by_role('button',name='Online street map',exact=True).click()
  page.get_by_text('OpenFreeMap is unavailable',exact=False).wait_for(timeout=20000)
  assert page.locator('.offline-geo>svg').count()>0
  print('PASS external map unavailable -> working offline geographic fallback',flush=True)
  assert not errors,errors
  mobile=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
  mobile.goto(url,wait_until='networkidle');mobile.locator('.twin-world .scene-canvas canvas').wait_for()
  assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  print('PASS mobile layout; no JavaScript exceptions',flush=True)
  b.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
