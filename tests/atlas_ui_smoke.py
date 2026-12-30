"""Verify the actual built Atlas app at FastAPI's same-origin entry point."""
import os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url='http://127.0.0.1:8767'
server=subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port','8767'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
tabs=['Atlas','Overview','Delivery times','Demand','Routes','Warehouses','Costs']
shots=Path(os.environ.get('SCREENSHOT_DIR','/tmp/atlas-shots'));shots.mkdir(parents=True,exist_ok=True)
try:
 for _ in range(60):
  try:urllib.request.urlopen(url+'/api/health',timeout=.5);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError('API unreachable')
 with sync_playwright() as p:
  b=p.chromium.launch(headless=True,executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'),args=['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage','--no-zygote','--use-gl=angle','--in-process-gpu','--ignore-gpu-blocklist'])
  page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url,wait_until='networkidle')
  def nav(tab,page=page):
   node=page.locator('.atlas-navigation button').nth(tabs.index(tab))
   node.click();assert node.get_attribute('aria-current')=='page'
  page.locator('.offline-geo>svg').wait_for()
  assert page.locator('.geo-point').count()==2565
  assert page.locator('.geo-hub[aria-label$=", selected"]').count()==2
  page.locator('.scenario-strip button').nth(2).click()
  assert page.get_by_label('Scenario hub count').input_value()=='3'
  assert page.locator('.geo-hub[aria-label$=", selected"]').count()==3
  assert '46.7%' in page.locator('.instrument-selection').inner_text()
  page.locator('.geo-hub[aria-label$=", selected"]').first.press('Enter')
  assert page.locator('.atlas-inspect h3').inner_text().startswith('Candidate hub')
  page.get_by_role('button',name='Clear selected point').click()
  initial=page.locator('.offline-geo>svg').get_attribute('viewBox')
  page.get_by_role('button',name='Zoom geographic map in').click()
  assert page.locator('.offline-geo>svg').get_attribute('viewBox')!=initial
  page.get_by_role('button',name='Reset geographic map zoom').click()
  assert page.locator('.offline-geo>svg').get_attribute('viewBox')==initial
  page.screenshot(path=str(shots/'01-Atlas.png'))
  page.get_by_role('button',name='How to use').click()
  assert page.locator('dialog.atlas-help[open]').is_visible()
  assert page.get_by_text('Click a demand dot or warehouse diamond',exact=False).is_visible()
  page.screenshot(path=str(shots/'08-Guide.png'))
  page.get_by_role('button',name='Close guide').click()
  page.route('https://tiles.openfreemap.org/**',lambda r:r.abort())
  page.get_by_role('button',name='Online street map',exact=False).click()
  page.get_by_text('OpenFreeMap is unavailable',exact=False).wait_for(timeout=20000)
  assert page.locator('.offline-geo>svg').is_visible()
  page.get_by_role('button',name='3D',exact=True).click()
  page.locator('.scene-canvas canvas').wait_for(timeout=15000)
  page.get_by_role('button',name='Geographic map',exact=True).click()
  page.get_by_role('button',name='Replay',exact=True).click()
  page.locator('.route-plot svg').wait_for()
  page.get_by_role('button',name='Play route replay').click()
  page.wait_for_timeout(800)
  assert int(page.get_by_label('Route replay position').input_value())>0
  page.get_by_role('button',name='Pause route replay').click()
  page.get_by_role('button',name='Back to map').click()
  print('PASS Atlas map, 3D, scenario selection, help, replay, blocked tile fallback',flush=True)
  for i,tab in enumerate(tabs[1:],2):
   nav(tab)
   assert page.locator('.atlas-header').is_visible()
   if tab=='Overview':
    assert page.get_by_text('2,06,431',exact=True).is_visible()
   if tab=='Delivery times':
    assert '106.2' in page.locator('.hero-number').first.inner_text()
    page.get_by_role('button',name='Estimate delivery time').click(timeout=15000)
    page.get_by_test_id('eta-result').wait_for(timeout=15000)
    page.locator('.v4-lab').first.screenshot(path=str(shots/'10-ETA-Inference.png'))
    page.get_by_text('Detailed evidence · region by region',exact=True).click()
    assert page.locator('details[open] table').is_visible()
    page.get_by_text('Detailed evidence · region by region',exact=True).click()
   if tab=='Demand':
    page.get_by_label('Historical demand date').fill('0')
    assert page.get_by_role('heading',name='Regional demand · 09-25').is_visible()
    page.get_by_label('Demand region').select_option(index=1)
    page.get_by_label('Orders per rider day').fill('100')
    assert page.locator('.scenario-readout strong').inner_text().isdigit()
    page.get_by_role('button',name='Forecast next day').click(timeout=15000)
    page.get_by_test_id('demand-result').wait_for(timeout=15000)
    page.get_by_role('button',name='Solve city allocation').click()
    page.get_by_text('Evaluated city',exact=True).wait_for(timeout=15000)
   if tab=='Routes':
    page.get_by_label('Historical route').select_option('7')
    page.locator('.route-plot svg').wait_for()
    page.get_by_role('button',name='Play route replay').click()
    page.wait_for_timeout(800)
    assert int(page.get_by_label('Route replay position').input_value())>0
    page.get_by_role('button',name='Pause route replay').click()
    page.get_by_label('Route replay position').fill('20')
    assert 'Position 21' in page.locator('.timeline-track').inner_text()
   if tab=='Warehouses':
    page.locator('.scenario-strip button').nth(3).click()
    assert page.locator('.geo-hub[aria-label$=", selected"]').count()==4
    assert '11.99' in page.locator('.instrument-stat strong').first.inner_text()
    page.get_by_role('button',name='Solve 4-warehouse scenario').click()
    page.get_by_text('Sites in solved scenario',exact=True).wait_for(timeout=15000)
   if tab=='Costs':
    page.locator('.cost-row').first.wait_for()
    assert page.locator('.cost-row').count()==4
    page.locator('.cost-row').nth(1).click()
    assert page.locator('.forecast-strip strong').first.inner_text()=='2'
    page.get_by_label('Assumed fee per order').fill('30')
    page.locator('.cost-row').first.wait_for()
    assert '-' not in page.locator('.forecast-strip strong').last.inner_text()
    page.get_by_role('button',name='Reset assumptions').click()
    page.locator('.cost-row').first.wait_for()
    page.get_by_role('button',name='Stress test costs').click()
    page.get_by_text('Minimax-regret warehouse count',exact=True).wait_for(timeout=15000)
   page.screenshot(path=str(shots/f'{i:02}-{tab}.png'),full_page=True)
   print('PASS desktop',tab,flush=True)
  page.get_by_role('button',name='AI Copilot').click()
  page.get_by_role('button',name='Compare 3 hubs',exact=True).click()
  page.locator('.message-bubble.assistant').filter(has_text='14.68 km').wait_for()
  page.get_by_role('button',name='Open relevant view').click()
  assert page.get_by_label('Scenario hub count').input_value()=='3'
  page.get_by_role('button',name='Current weather',exact=True).first.click()
  page.locator('.weather-dialog[open]').wait_for()
  assert page.get_by_label('Weather city').input_value()=='Yantai'
  page.locator('.weather-temp,.weather-dialog .notice[role="status"]').first.wait_for(timeout=25000)
  print('PASS Copilot action and weather panel',flush=True)
  page.get_by_role('button',name='Close weather').click()
  assert not errors,errors
  mobile=b.new_page(viewport={'width':390,'height':844});mobile.on('pageerror',lambda e:errors.append(str(e)));mobile.goto(url,wait_until='networkidle')
  for tab in tabs:
   nav(tab,mobile);mobile.wait_for_timeout(250)
   assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(tab,mobile.evaluate('[document.documentElement.scrollWidth,innerWidth]'))
   assert mobile.locator('.atlas-header').is_visible()
   if tab=='Atlas':mobile.screenshot(path=str(shots/'09-Mobile.png'),full_page=True)
   print('PASS mobile',tab,flush=True)
  assert not errors,errors
  b.close()
finally:
 server.terminate()
 try:server.wait(timeout=10)
 except subprocess.TimeoutExpired:server.kill()
