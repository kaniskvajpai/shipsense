"""FastAPI serving versioned historical benchmarks and scenario calculations."""
import hashlib,json,sqlite3,logging,uuid,time,os,threading
from collections import defaultdict,deque
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,Field

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'benchmarks/v2'
DIST=ROOT/'web/dist'
TABLES={'demand_daily','demand_daily_regions','eta_daily','eta_regions','route_benchmark','route_example','warehouse_candidates','warehouse_demand_grid','warehouse_scenarios'}
log=logging.getLogger('uvicorn.error')
def verify_snapshot():
 manifest=json.loads((DATA/'manifest.json').read_text())
 if not manifest:raise ValueError('Empty benchmark manifest')
 v3=ROOT/'benchmarks/v3'
 if (v3/'manifest.json').exists():
  for name,expected in json.loads((v3/'manifest.json').read_text()).items():
   if hashlib.sha256((v3/name).read_bytes()).hexdigest()!=expected:raise ValueError('Transfer artifact integrity failed')
 v4=ROOT/'benchmarks/v4'
 for name,expected in json.loads((v4/'planning_manifest.json').read_text()).items():
  if hashlib.sha256((v4/name).read_bytes()).hexdigest()!=expected:raise ValueError('V4 planning artifact integrity failed')
 for name,expected in manifest.items():
  if hashlib.sha256((DATA/name).read_bytes()).hexdigest()!=expected:raise ValueError('Benchmark artifact integrity failed')
 with sqlite3.connect((DATA/'analytics.sqlite').resolve().as_uri()+'?mode=ro',uri=True) as db:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Analytics integrity failed')
@asynccontextmanager
async def lifespan(app):
 verify_snapshot()
 from api.eta_service import load,load_specialist
 from api.operations_store import init
 load()
 load_specialist()
 init()
 yield
app=FastAPI(title='ShipSense 4.0 Atlas',version='4.0.0',description='Historical logistics intelligence and separate live weather. Not live delivery operations.',lifespan=lifespan)
_buckets={};_rate_lock=threading.Lock()
@app.middleware('http')
async def rate_limit(request:Request,call_next):
 if request.method=='POST' and request.url.path.startswith('/api/'):
  length=request.headers.get('content-length')
  if length is None or not length.isdecimal():return JSONResponse({'detail':'Content-Length required'},status_code=411)
  if int(length)>16384:return JSONResponse({'detail':'Request too large'},status_code=413)
  # Process-local defense; deploy behind a gateway for a distributed limit.
  now=time.monotonic();client=request.client.host if request.client else 'unknown';key=(client,request.url.path)
  with _rate_lock:
   for k in list(_buckets):
    if not _buckets[k] or now-_buckets[k][-1]>=60:del _buckets[k]
   if key not in _buckets and len(_buckets)>=4096:return JSONResponse({'detail':'Service busy'},status_code=429)
   b=_buckets.setdefault(key,deque())
   while b and now-b[0]>=60:b.popleft()
   cap=10 if request.url.path in ('/api/copilot/ask','/api/v4/network/capacity') else 60
   if len(b)>=cap:return JSONResponse({'detail':'Too many requests; retry later'},status_code=429,headers={'Retry-After':'60'})
   b.append(now)
 return await call_next(request)
@app.middleware('http')
async def request_context(request:Request,call_next):
 request_id=str(uuid.uuid4());start=time.monotonic()
 try:response=await call_next(request)
 except Exception:
  log.exception('request_id=%s handler_error',request_id)
  response=JSONResponse({'detail':'Internal service error','request_id':request_id},status_code=500)
 response.headers['X-Request-ID']=request_id
 response.headers['X-Content-Type-Options']='nosniff'
 response.headers['Referrer-Policy']='no-referrer'
 response.headers['X-Frame-Options']='DENY'
 if request.url.path=='/':
  response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://tiles.openfreemap.org; connect-src 'self' https://tiles.openfreemap.org; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
 if request.url.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
 log.info('request_id=%s method=%s path=%s status=%s ms=%.1f',request_id,request.method,request.url.path,response.status_code,(time.monotonic()-start)*1000)
 return response
@lru_cache(maxsize=16)
def rows(name):
 table=Path(name).stem
 if table not in TABLES:raise ValueError('Unknown analytics table')
 with sqlite3.connect((DATA/'analytics.sqlite').resolve().as_uri()+'?mode=ro',uri=True) as db:
  db.row_factory=sqlite3.Row
  order={'eta_daily':'date','eta_regions':'region_id','demand_daily':'date','demand_daily_regions':'date,region_id','route_benchmark':'route,method','route_example':'route,method,sequence','warehouse_candidates':'candidate_id','warehouse_demand_grid':'lat_bin,lng_bin','warehouse_scenarios':'hub_count'}[table]
  return [dict(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY {order}')]
@lru_cache(maxsize=1)
def metrics():
 return json.loads((DATA/'metrics.json').read_text(encoding='utf-8'))

@app.get('/api/health')
def health():
 return {'status':'ok','version':'4.0.0','benchmark_ready':(DATA/'metrics.json').exists()}
@app.get('/api/overview')
def overview():
 m=metrics();r=rows('route_benchmark.csv')
 groups={}
 for v in r:
  g=groups.setdefault(v['method'],{'method':v['method'],'stops':0,'matrix_travel_min':0.,'late_stops':0,'soft_window_late_min':0.})
  for k in ('stops','matrix_travel_min','late_stops','soft_window_late_min'):g[k]+=v[k]
 return {'metrics':m,'route_totals':list(groups.values()),'warehouse':rows('warehouse_scenarios.csv')}
@app.get('/api/eta')
def eta():
 return {'metrics':metrics()['eta'],'daily':rows('eta_daily.csv'),'regions':rows('eta_regions.csv'),'split':metrics()['split']}
@app.get('/api/demand')
def demand():
 return {'metrics':metrics()['demand'],'daily':rows('demand_daily.csv'),'regions':rows('demand_daily_regions.csv')}
@app.get('/api/routes')
def routes():
 return {'benchmark':rows('route_benchmark.csv'),'pilot_count':metrics()['route_pilot_n']}
@app.get('/api/routes/{route_id}/geometry')
def route_geometry(route_id:int):
 if not 1<=route_id<=metrics()['route_pilot_n']:raise HTTPException(404,'Unknown route')
 return {'route':route_id,'points':[r for r in rows('route_example.csv') if r['route']==route_id]}
@app.get('/api/warehouse')
def warehouse():
 return {'scenarios':rows('warehouse_scenarios.csv'),'candidates':rows('warehouse_candidates.csv'),'demand':rows('warehouse_demand_grid.csv')}
class Scenario(BaseModel):
 fixed_hub_cost:float=Field(default=5000,ge=0,le=1e9,allow_inf_nan=False)
 proxy_cost_per_km:float=Field(default=1,ge=0,le=1e5,allow_inf_nan=False)
 fee_per_order:float=Field(default=8,ge=0,le=1e5,allow_inf_nan=False)
@app.post('/api/scenario')
def scenario(s:Scenario):
 results=[]
 for row in rows('warehouse_scenarios.csv'):
  n=row['test_orders'];cost=s.fixed_hub_cost*row['hub_count']+s.proxy_cost_per_km*row['test_weighted_km']
  results.append({'hub_count':row['hub_count'],'cost':cost,'cost_per_order':cost/n,'fee_revenue_proxy':s.fee_per_order*n,'contribution_proxy':s.fee_per_order*n-cost,'orders':n})
 best=min(results,key=lambda x:(x['cost'],x['hub_count']))
 return {'scenarios':results,'lowest_cost_hubs':best['hub_count'],'assumptions':s.model_dump(),'disclaimer':'Hypothetical straight-line cost and fixed demand; not actual revenue, cost savings or optimized customer pricing.'}

@app.get('/api/transfer')
def transfer():
 p=ROOT/'benchmarks/v3/transfer_metrics.json'
 if not p.exists():return {'available':False}
 return {'available':True,**json.loads(p.read_text(encoding='utf-8'))}

from api.live_weather import router as weather_router
from api.copilot import router as copilot_router
from api.eta_service import router as eta_v4_router
from api.planning_v4 import router as planning_v4_router
app.include_router(weather_router)
app.include_router(copilot_router)
app.include_router(eta_v4_router)
app.include_router(planning_v4_router)

# Same-origin production mode; Vite proxy handles local frontend development.
if (DIST/'assets').exists():
 app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
@app.get('/',include_in_schema=False)
def index():
 if (DIST/'index.html').exists():return FileResponse(DIST/'index.html')
 return {'status':'API ready','frontend':'Run npm install and npm run build in web/, then restart the API.'}
