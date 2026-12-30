"""Maritime Command UI-only regression, including live WebGL pointer interactions."""
import os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
port=8766;url=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port',str(port)],cwd=root)
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API not reachable')
 with sync_playwright() as p:
  launch={'headless':True,'args':['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']}
  if os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
   launch['executable_path']=os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE'];launch['args']+=['--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist']
  browser=p.chromium.launch(**launch)
  page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
  errors=[];blocked=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda msg:blocked.append(msg.text) if 'Content Security Policy' in msg.text else None)
  page.goto(url,wait_until='networkidle');page.get_by_role('button',name='Command centre',exact=True).click();page.get_by_role('heading',name='Command centre').wait_for()
  page.evaluate('document.fonts.ready');assert page.evaluate('document.fonts.check(\'16px "Inter"\') && document.fonts.check(\'16px "JetBrains Mono"\')')
  assert page.get_by_text('2,06,431',exact=True).is_visible()
  assert page.get_by_text('↓ 19.6%',exact=True).is_visible()
  assert 'JetBrains Mono' in page.locator('.kpi-value').first.evaluate('(n)=>getComputedStyle(n).fontFamily')
  canvas=page.locator('.scene-canvas canvas');canvas.wait_for();rect=canvas.bounding_box();assert rect
  shot=Path(os.environ.get('SCREENSHOT_DIR','/tmp/maritime-preview'));shot.mkdir(parents=True,exist_ok=True)
  page.screenshot(path=str(shot/'maritime-overview.png'),full_page=True)
  # Locate a populated grid cell via real raycasts rather than guessing cell IDs.
  found=False
  for yy in (0.50,0.55,0.58,0.62,0.66,0.46):
   for xx in (0.50,0.54,0.58,0.46,0.42,0.62,0.38,0.66):
    page.mouse.move(rect['x']+rect['width']*xx,rect['y']+rect['height']*yy);page.wait_for_timeout(70)
    if page.locator('.scene-focus').get_by_text('Grid ID',exact=True).count():
     for text in ['Order volume','Nearest hub distance','Peak share']:assert page.locator('.scene-focus').get_by_text(text,exact=True).is_visible()
     page.screenshot(path=str(shot/'maritime-spatial-tooltip.png'),full_page=True)
     found=True;break
   if found:break
  assert found,'No grid-cell raycast hover found'
  old=canvas.screenshot();page.mouse.move(rect['x']+rect['width']*.45,rect['y']+rect['height']*.43);page.mouse.down();page.mouse.move(rect['x']+rect['width']*.53,rect['y']+rect['height']*.48,steps=6);page.mouse.up()
  assert canvas.screenshot()!=old,'Orbit did not update rendered canvas'
  old=canvas.screenshot();page.mouse.wheel(0,-230);page.wait_for_timeout(200)
  assert canvas.screenshot()!=old,'Zoom did not update canvas'
  page.get_by_role('button',name='Reset view').click();page.locator('.scene-canvas canvas').wait_for()
  print('PASS real WebGL grid raycast, orbit, zoom, reset and offline fonts',flush=True)
  chart=page.locator('.chart svg').first;chart.scroll_into_view_if_needed();chart.hover(position={'x':300,'y':70});assert page.locator('.chart-tooltip').is_visible()
  page.screenshot(path=str(shot/'maritime-chart-tooltip.png'),full_page=True)
  for tab in ['ETA intelligence','Demand & capacity','Route replay','Warehouse network','Cost & pricing']:
   page.get_by_role('button',name=tab,exact=True).click();page.get_by_role('heading',name=tab,exact=True).wait_for()
   if tab=='Route replay':
    target=page.locator('tbody tr').nth(4);route_id=target.locator('td').first.inner_text();method=target.locator('td').nth(3).inner_text();target.click()
    assert page.get_by_label('Historical route',exact=True).input_value()==route_id
    assert page.get_by_role('button',name=method,exact=True).evaluate("(n)=>n.classList.contains('chosen')")
    assert 'selected' in target.get_attribute('class')
    page.locator('.scene-canvas canvas').wait_for()
    page.screenshot(path=str(shot/'maritime-route.png'),full_page=True)
   if tab=='Warehouse network':
    page.get_by_role('slider').fill('4');assert page.get_by_text('11.99',exact=False).count()>0
    page.screenshot(path=str(shot/'maritime-network.png'),full_page=True)
   if tab=='Cost & pricing':
    page.get_by_label('Fixed hub cost / test period').fill('100000000');page.wait_for_timeout(500);assert page.get_by_text('Under your inputs',exact=True).is_visible()
   print('PASS',tab,flush=True)
  assert not errors,errors;assert not blocked,blocked
  mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
  mobile.goto(url,wait_until='networkidle');mobile.get_by_role('button',name='Command centre',exact=True).click();mobile.get_by_role('heading',name='Command centre').wait_for()
  assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  mobile.screenshot(path=str(shot/'maritime-mobile.png'),full_page=True)
  print('PASS mobile viewport; no horizontal overflow or JS/CSP errors',flush=True)
  browser.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
