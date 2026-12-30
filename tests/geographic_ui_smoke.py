"""Check offline map on the built app, including blocked online tiles."""
import os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];url='http://127.0.0.1:8767'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port','8767'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API unreachable')
 with sync_playwright() as p:
  b=p.chromium.launch(headless=True,executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'),args=['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage','--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist'])
  page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url,wait_until='networkidle')
  page.get_by_role('button',name='Geographic map',exact=True).click()
  page.locator('.offline-geo>svg').wait_for()
  assert page.locator('.geo-point').count()==2565
  assert page.locator('.offline-geo>svg g path').count()>0
  page.get_by_label('Scenario hub count').select_option('3')
  assert page.get_by_role('button',name='Candidate hub 3, selected',exact=True).count()==1 or page.get_by_role('button',name='Candidate hub 1, selected',exact=True).count()==1 or page.locator('.geo-hub[aria-label$=", selected"]').count()==3
  assert page.locator('.geo-hub[aria-label$=", selected"]').count()==3
  page.locator('.geo-hub[aria-label$=", selected"]').first.press('Enter')
  assert page.locator('.twin-context h3').inner_text().startswith('Candidate hub')
  page.get_by_role('button',name='Zoom geographic map in').click()
  assert page.locator('.offline-geo>svg').get_attribute('viewBox')!='0 0 1000 880'
  page.get_by_role('button',name='Reset geographic map zoom').click()
  page.screenshot(path=str(root.parent/'ShipSense_Offline_Geographic_Map.png'))
  print('PASS offline coastline, actual grid, hubs, inspection and zoom',flush=True)
  page.route('https://tiles.openfreemap.org/**',lambda r:r.abort())
  page.get_by_role('button',name='Online street map').click()
  page.get_by_text('OpenFreeMap is unavailable',exact=False).wait_for(timeout=20000)
  assert page.locator('.offline-geo>svg').is_visible()
  print('PASS blocked online tiles -> offline geographic map',flush=True)
  assert not errors,errors
  mobile=b.new_page(viewport={'width':390,'height':844});mobile.goto(url,wait_until='networkidle')
  mobile.get_by_role('button',name='Geographic map',exact=True).click()
  assert mobile.locator('.offline-geo>svg').is_visible()
  assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  print('PASS mobile offline map',flush=True)
  b.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
